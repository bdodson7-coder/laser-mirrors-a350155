r"""Run with .venv\Scripts\python.exe -B -m unittest nn.test_rect_reset_features."""
import unittest
from pathlib import Path

import torch

from .rect_reset_features import RepeatHead, is_rectangle, make_batch, trace


class RectangleTests(unittest.TestCase):
    def test_reference_cases(self):
        root = Path(__file__).resolve().parents[1]
        champion = "".join((root / "records/board_7x7_472_raw.txt").read_text().split()[1:])
        for n, board, hits, first, second, length, bridge, corners in [
            (7, champion, 472, 0, 256, 216, 40, (0, 6, 42, 48)),
            (7, r"\\...\\.\\.\\...\\\..../.\....\\/...\\.//.\\...//",
             428, 0, 220, 208, 12, (0, 6, 42, 48)),
            (7, r"\\...\\.\\.\\...\\\....\\/...\\.//.\\...//\...../",
             378, 0, 188, 176, 12, (0, 6, 35, 41)),
            (5, "\\\\\\.\\ /\\\\\\\\ /./\\\\ \\/\\// \\\\/./".replace(" ", ""),
             120, 40, 68, 12, 16, (5, 9, 15, 19)),
        ]:
            with self.subTest(hits=hits):
                reset, cells = trace(n, 0, board)
                self.assertEqual((reset.hits, reset.first, reset.second, reset.length, reset.bridge),
                                 (hits, first, second, length, bridge))
                self.assertEqual(reset.mask, sum(1 << i for i in corners))
                self.assertEqual(cells[:, -1].nonzero().flatten().tolist(), list(corners))

    def test_negative_and_direction(self):
        self.assertFalse(is_rectangle(0b1111, 7))
        self.assertFalse(is_rectangle(sum(1 << i for i in (0, 6, 35, 40)), 7))
        reset, cells = trace(3, 1, ".\\.......")
        self.assertEqual((reset.hits, reset.score, reset.mask), (1, 0, 0))
        self.assertEqual(cells[1].tolist(), [1, 0, 1, 0, 0, 0, 0])
        self.assertEqual(cells[2].tolist(), [1, 0, 0, 0, 1, 0, 0])

    def test_training(self):
        features, target = make_batch(7, [(1, "." * 49),
            (0, r"\\...\\.\\.\\...\\\..../.\....\\/...\\.//.\\...//")])
        self.assertEqual(features.shape, (2, 53, 15))
        self.assertEqual(target.tolist(), [0, 208])
        self.assertFalse(features[:, :4].any())
        encoder = torch.nn.Sequential(torch.nn.Linear(15, 16),
                                      torch.nn.TransformerEncoderLayer(16, 2, 32, batch_first=True))
        head = RepeatHead(16)
        loss = head.loss(encoder(features), target)
        loss.backward()
        self.assertTrue(torch.isfinite(loss))
        for weight in (head.proj.weight, encoder[0].weight):
            self.assertTrue(torch.isfinite(weight.grad).all() and weight.grad.abs().sum() > 0)


if __name__ == "__main__":
    unittest.main()
