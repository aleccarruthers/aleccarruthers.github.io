import unittest
from unittest.mock import Mock

import torch

from scenic import CENTERS, DIRECTIONS, WEIGHTS, field, reference, sample, shift


class TransportTests(unittest.TestCase):
    def setUp(self):
        torch.set_num_threads(1)
        self.z = torch.tensor([[.2, .1], [-1., .4]], dtype=torch.float64)

    def test_endpoints(self):
        mean = WEIGHTS.double() @ CENTERS.double()
        for amplitude in [0., 1.5]:
            start = field(self.z, self.z.new_tensor(1.), amplitude)
            torch.testing.assert_close(self.z-start, mean.expand_as(self.z))
            end = field(self.z, self.z.new_tensor(0.), amplitude)
            torch.testing.assert_close(end, -self.z)

    def test_moving_frame(self):
        t = self.z.new_tensor(.27)
        offset, speed = shift(t, 1.5)
        torch.testing.assert_close(field(self.z+offset, t, 1.5),
                                   field(self.z, t, 0.)+speed)
        torch.testing.assert_close(reference(self.z, 128), reference(self.z, 128, 1.5),
                                   atol=1e-5, rtol=0)

    def test_detour_derivatives_and_travel(self):
        t = torch.linspace(0, 1, 101, dtype=torch.float64)[:, None]
        for route in [*DIRECTIONS, "zigzag"]:
            with self.subTest(route=route):
                offset, velocity = shift(t, 1.5, route)
                _, derivative = torch.func.jvp(
                    lambda time: shift(time, 1.5, route)[0], (t,), (torch.ones_like(t),))
                torch.testing.assert_close(velocity, derivative)
                for values in (offset, velocity):
                    torch.testing.assert_close(values[[0, -1]], torch.zeros_like(values[[0, -1]]))
                distance = offset.diff(dim=0).norm(dim=1).sum().item()
                self.assertAlmostEqual(distance, 0 if route == "base" else 3)

    def test_mirrored_and_alternating_offsets(self):
        t = self.z.new_tensor([[.75], [.5], [.25]])
        right, _ = shift(t, 1.5)
        torch.testing.assert_close(shift(t, 1.5, "left")[0], -right)
        torch.testing.assert_close(shift(t, 1.5, "up")[0], right.flip(1))
        torch.testing.assert_close(shift(t, 1.5, "down")[0], -right.flip(1))
        torch.testing.assert_close(shift(t, 1.5, "zigzag")[0],
                                   self.z.new_tensor([[.75, 0], [0, 0], [-.75, 0]]))

    def test_calls_and_time_direction(self):
        for method in ['Euler', 'midpoint', 'MeanFlow']:
            predict = Mock(side_effect=lambda x, r, t: torch.ones_like(x))
            path = sample(predict, self.z, 4, method)
            self.assertEqual(predict.call_count, 4)
            torch.testing.assert_close(path[-1], self.z-1)
            for i, call in enumerate(predict.call_args_list):
                _, r, t = call.args
                self.assertEqual(t[0].item(), 1-i/4)
                self.assertEqual(r[0].item(), 1-(i+(method == 'MeanFlow'))/4)


if __name__ == '__main__':
    unittest.main()
