"""Run from the project root after compiling CycleResetSearch.java."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

import torch

if __package__:
    from . import cyclereset_net as c
else:
    import cyclereset_net as c


class CycleTests(unittest.TestCase):
    def test_detector_and_learning(self):
        torch.set_num_threads(1)
        torch.manual_seed(5)
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp)/"sample.tsv"
            out = Path(tmp)/"labels.tsv"
            src.write_text("\n".join(c.POOL.read_text().splitlines()[:128])+"\n")
            c.java(1, "--labels", src, out)
            data = []
            for line in out.read_text().splitlines():
                h, col, flat, *a = line.split("\t")
                data.append(c.Label(int(h), int(col), flat, *map(int, a[:7])))
            champion = next(a for a in data if a.hits == 472)
            self.assertEqual((champion.l4, champion.depth, champion.asym), (216, 2, 0))
            self.assertTrue(any(a.mixed >= 4 and a.asym for a in data))
            for ex in data:
                for mask, size in ((ex.mask4, 4), (ex.mask6, 6)):
                    if not mask:
                        continue
                    self.assertEqual(mask.bit_count(), size)
                    for axis in (0, 1):
                        vals = [divmod(k,7)[axis] for k in range(49) if mask & (1<<k)]
                        self.assertTrue(all(vals.count(x)==2 for x in vals))
            if not torch.cuda.is_available():
                self.skipTest("CUDA training requires a GPU")
            args = SimpleNamespace(batch=64, epochs=1, samples=128)
            m = c.CycleNet().cuda()
            opt = torch.optim.AdamW(m.parameters())
            scaler = torch.amp.GradScaler("cuda")
            tensors = c.encode(data, "cuda")
            self.assertEqual(tensors[1].shape, (len(data),53,18))
            self.assertEqual(tensors[2].shape, (len(data),4))
            rel = c.build_ray_rel_matrix(7, "cuda")
            old = c.CKPT
            try:
                c.CKPT = Path(tmp)/"test.pt"
                c.train(m, opt, scaler, tensors, rel, args)
            finally:
                c.CKPT = old
            self.assertTrue((m.spring_head.weight.grad.abs().sum(1)>0).all())
            self.assertTrue(c.generate(m, data, tensors, rel, args, c.load_pool(c.POOL)))


if __name__ == "__main__":
    unittest.main()

