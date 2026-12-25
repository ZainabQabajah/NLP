# Trains the Seq2Seq model on dataset.json and saves it (Chapter 11, Codes 11.3 and 11.4)
# Usage: python train.py
import json
import random
import sys
import time

import torch
import torch.nn as nn
import torch.optim as optim

from model import EOS, FOLDER, SOS, UNK, Seq2Seq, clean, save_model, to_ids

EPOCHS = 40
LEARNING_RATE = 0.001
WORD_DROPOUT = 0.1   # hide 10% of the question's words, so the model does not memorise one wording

sys.stdout.reconfigure(encoding="utf-8")
torch.manual_seed(0)
random.seed(0)

# ---------- 1. Data: every answer has several wordings of its question ----------
data = json.loads((FOLDER / "dataset.json").read_text(encoding="utf-8"))
pairs = [(clean(question), row["answer"].split()) for row in data for question in row["questions"]]
question_words = sorted({UNK} | {word for question, _ in pairs for word in question})
answer_words = sorted({SOS, EOS, UNK} | {word for _, answer in pairs for word in answer})
print(f"{len(pairs)} training pairs, {len(data)} answers, "
      f"{len(question_words)} question words, {len(answer_words)} answer words")

# ---------- 2. Training with teacher forcing ----------
model = Seq2Seq(question_words, answer_words)
optimizer = optim.Adam(model.parameters(), lr=LEARNING_RATE)
criterion = nn.CrossEntropyLoss()
start = time.time()

for epoch in range(1, EPOCHS + 1):
    random.shuffle(pairs)
    total = 0
    for question, answer in pairs:
        question = [UNK if random.random() < WORD_DROPOUT else word for word in question]
        decoder_input = to_ids([SOS] + answer, model.answer_vocab)   # the correct previous words
        target = to_ids(answer + [EOS], model.answer_vocab)          # the words to predict

        state = model.encoder(to_ids(question, model.question_vocab))
        scores, _ = model.decoder(decoder_input, state)
        loss = criterion(scores, target)

        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        total += loss.item()
    if epoch % 5 == 0 or epoch == 1:
        print(f"epoch {epoch:2}/{EPOCHS}  loss {total / len(pairs):.4f}  ({time.time() - start:.0f}s)")

save_model(model.eval())

# ---------- 3. Test on wordings the model has never seen ----------
correct = 0
for row in data:
    reply = " ".join(word for word, _ in model.generate(row["test"]))
    if reply == row["answer"]:
        correct += 1
    else:
        print(f"  MISS  {row['test']}  ->  {reply}")
print(f"Correct answers on unseen wordings: {correct}/{len(data)}")
