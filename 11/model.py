# The Seq2Seq model: an LSTM encoder and an LSTM decoder
# (Chapter 11, Codes 11.1, 11.2 and 11.5, with nn.LSTM in place of nn.GRU)
import re
from pathlib import Path

import torch
import torch.nn as nn

FOLDER = Path(__file__).parent
MODEL_FILE = FOLDER / "salah_model.pt"
HIDDEN_SIZE = 128
SOS, EOS, UNK = "<sos>", "<eos>", "<unk>"   # start, end, unknown word


def clean(question):
    """Split a question into words and unify spelling, so العشاء and عشا are one word."""
    text = re.sub("[\u064b-\u0652\u0640]", "", question)          # remove diacritics
    text = re.sub("[إأآ]", "ا", text).replace("ى", "ي").replace("ة", "ه").replace("ء", "")
    text = re.sub(r"[^\w\s]", " ", text)                          # remove punctuation
    return [re.sub(r"^(وال|بال|لل|ال)(?=\w{3})", "", word) for word in text.split()]


def to_ids(words, vocab):
    return torch.tensor([vocab.get(word, vocab[UNK]) for word in words], dtype=torch.long)


class Encoder(nn.Module):
    """Reads the whole question and returns its summary: the pair (state_h, state_c)."""

    def __init__(self, vocab_size, hidden_size):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, hidden_size)
        self.lstm = nn.LSTM(hidden_size, hidden_size)

    def forward(self, question_ids):
        _, state = self.lstm(self.embedding(question_ids))
        return state


class Decoder(nn.Module):
    """Takes the previous word and the state, and scores every possible next word."""

    def __init__(self, vocab_size, hidden_size):
        super().__init__()
        self.embedding = nn.Embedding(vocab_size, hidden_size)
        self.lstm = nn.LSTM(hidden_size, hidden_size)
        self.out = nn.Linear(hidden_size, vocab_size)

    def forward(self, word_ids, state):
        output, state = self.lstm(self.embedding(word_ids), state)
        return self.out(output), state


class Seq2Seq(nn.Module):
    def __init__(self, question_words, answer_words):
        super().__init__()
        self.question_words, self.answer_words = question_words, answer_words
        self.question_vocab = {word: i for i, word in enumerate(question_words)}
        self.answer_vocab = {word: i for i, word in enumerate(answer_words)}
        self.encoder = Encoder(len(question_words), HIDDEN_SIZE)
        self.decoder = Decoder(len(answer_words), HIDDEN_SIZE)

    @torch.no_grad()
    def generate(self, question, max_len=40):
        """Greedy decoding: pick the most likely word, feed it back in, stop at <eos>."""
        words = clean(question) or [UNK]
        state = self.encoder(to_ids(words, self.question_vocab))
        previous, result = SOS, []
        for _ in range(max_len):
            scores, state = self.decoder(to_ids([previous], self.answer_vocab), state)
            probabilities = torch.softmax(scores[0], dim=0)
            best = int(probabilities.argmax())
            previous = self.answer_words[best]
            if previous == EOS:
                break
            result.append((previous, float(probabilities[best])))
        return result


def save_model(model):
    torch.save({"question_words": model.question_words, "answer_words": model.answer_words,
                "weights": model.state_dict()}, MODEL_FILE)


def load_model():
    saved = torch.load(MODEL_FILE, map_location="cpu", weights_only=True)
    model = Seq2Seq(saved["question_words"], saved["answer_words"])
    model.load_state_dict(saved["weights"])
    return model.eval()
