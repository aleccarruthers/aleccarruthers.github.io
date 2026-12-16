"""Time runs from data (0) to noise (1) during training, backwards at sampling."""
import argparse
import json
import math
from pathlib import Path
import shutil
import subprocess
import sys
import time

import torch
from torch import nn

CENTERS = torch.tensor([[-2., 1.], [-1., -1.6], [0., 1.8], [0.5, -0.2],
                        [2., -1.], [2.2, 1.5]])
WEIGHTS = torch.tensor([.22, .18, .20, .21, .15, .04])
SIGMA = .19
BUDGETS = (1, 2, 4, 8)


DIRECTIONS = {"base": (0, 0), "right": (1, 0), "left": (-1, 0),
              "up": (0, 1), "down": (0, -1)}


def shift(t, amplitude, route="right"):
    """Offset and its time derivative. Sampling runs from t=1 to t=0."""
    if route == "zigzag":
        # Two opposite half-size excursions preserve total travel and peak speed.
        axis = t.new_tensor([amplitude / 2, 0.])
        sign = torch.sign(t - .5)
        return (sign * torch.sin(2 * math.pi * t)**2 * axis,
                sign * 2 * math.pi * torch.sin(4 * math.pi * t) * axis)
    axis = t.new_tensor(DIRECTIONS[route]) * amplitude
    return torch.sin(math.pi*t)**2 * axis, math.pi*torch.sin(2*math.pi*t) * axis


def field(x, t, amplitude, route="right"):
    """Conditional mean of noise - data given the intermediate position."""
    offset, speed = shift(t, amplitude, route)
    centers = CENTERS.to(x)
    residual = (x - offset)[:, None, :] - (1-t)*centers
    variance = t**2 + (1-t)**2 * SIGMA**2
    logits = WEIGHTS.to(x).log() - residual.square().sum(-1)/(2*variance)
    slope = (t - (1-t)*SIGMA**2)/variance
    velocity = slope*residual - centers
    return speed + (logits.softmax(-1)[..., None] * velocity).sum(1)


def reference(z, steps, amplitude=0., history=None, route="right"):
    x = z.double()
    if history is not None:
        history.append(x)
    h = -1/steps
    for i in range(steps):
        t = x.new_tensor(1-i/steps)
        k1 = field(x, t, amplitude, route)
        k2 = field(x+h*k1/2, t+h/2, amplitude, route)
        k3 = field(x+h*k2/2, t+h/2, amplitude, route)
        k4 = field(x+h*k3, t+h, amplitude, route)
        x = x + h*(k1+2*k2+2*k3+k4)/6
        if history is not None:
            history.append(x)
    return x


def rmse(x, y):
    return (x-y).square().sum(1).mean().sqrt().item()


def train(args, seed, amplitude, meanflow, route="right", checkpoint=None):
    torch.manual_seed(seed)
    net = nn.Sequential(nn.Linear(4, 64), nn.SiLU(), nn.Linear(64, 64),
                        nn.SiLU(), nn.Linear(64, 64), nn.SiLU(), nn.Linear(64, 2))
    optimizer = torch.optim.Adam(net.parameters(), lr=.001)
    history = []
    start = time.perf_counter()
    for step in range(args.steps):
        index = torch.multinomial(WEIGHTS, args.batch, replacement=True)
        data = CENTERS[index] + SIGMA*torch.randn(args.batch, 2)
        noise = torch.randn_like(data)
        r, t = torch.randn(args.batch, 2).sub(.4).sigmoid().sort(1).values.split(1, 1)
        # Match the distribution of t and the entire RNG stream between objectives.
        diagonal = torch.rand_like(t) < .75
        r = torch.where(diagonal, t, r) if meanflow else t
        offset, speed = shift(t, amplitude, route)
        x = (1-t)*data + t*noise + offset
        velocity = noise-data+speed
        inputs = torch.cat([x, r, t], 1)
        target = velocity
        if meanflow:
            # Total derivative along the conditional path, holding destination r fixed.
            tangent = torch.cat([velocity, torch.zeros_like(t), torch.ones_like(t)], 1)
            with torch.no_grad():
                _, derivative = torch.func.jvp(net, (inputs,), (tangent,))
            target = velocity - (t-r)*derivative
        error = (net(inputs)-target).square().sum(1)
        loss = (error / (error.detach()+1e-3)).mean() if meanflow else error.mean()
        optimizer.zero_grad()
        loss.backward()
        optimizer.step()
        if not torch.isfinite(loss):
            raise RuntimeError(f'Nonfinite loss at update {step+1}')
        history.append(error.detach().mean().item())
        if checkpoint is not None:
            checkpoint(step + 1, net)
    return net.eval(), history, time.perf_counter()-start


def sample(predict, z, budget, method):
    steps = budget
    if method == 'midpoint':
        if budget % 2:
            raise ValueError('Midpoint requires an even budget')
        steps = budget//2
    x = z
    h = 1/steps
    path = [z]
    for i in range(steps):
        t = z.new_full((len(z), 1), 1-i*h)
        velocity = predict(x, t-h if method == 'MeanFlow' else t, t)
        if method == 'midpoint':
            velocity = predict(x-h*velocity/2, t-h/2, t-h/2)
        x = x-h*velocity
        path.append(x)
    return torch.stack(path)


@torch.no_grad()
def evaluate(net, amplitude, methods, z, truth):
    def predict(x, r, t):
        if net is None:
            return field(x, t[0, 0], amplitude)
        return net(torch.cat([x, r, t], 1))

    rows, paths = [], {}
    for method in methods:
        for budget in BUDGETS:
            if method == 'midpoint' and budget == 1:
                continue
            path = sample(predict, z, budget, method)
            paths[f'{method}-{budget}'] = path
            end = path[-1]
            row = dict(method=method, calls=budget, rmse=rmse(end, truth),
                       rare_mass=rare_mass(end))
            if method == 'MeanFlow' and budget == 2:
                row['composition_rmse'] = rmse(end, paths['MeanFlow-1'][-1])
            rows.append(row)
    return rows, paths


def rare_mass(x):
    return ((x-CENTERS[-1]).norm(dim=1) <= 3*SIGMA).double().mean().item()


def save(folder, name, obj):
    (folder/name).write_text(json.dumps(obj, indent=2, allow_nan=False)+'\n')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    parser.add_argument('--steps', type=int, default=10000)
    parser.add_argument('--batch', type=int, default=256)
    parser.add_argument('--samples', type=int, default=4096)
    parser.add_argument('--eval-seed', type=int, default=73520)
    parser.add_argument('--seeds', nargs='+', type=int, default=list(range(5)))
    parser.add_argument('--amplitude', type=float, default=1.5)
    args = parser.parse_args()
    if min(args.steps, args.batch, args.samples, args.amplitude) <= 0 or len(set(args.seeds)) != len(args.seeds):
        parser.error('Use positive sizes and amplitude, with unique seeds')
    torch.set_num_threads(1)
    out = args.output
    out.mkdir(parents=True)
    for script in Path(__file__).parent.glob('*.py'):
        shutil.copy(script, out)
    config = dict(vars(args), output=str(out), command=sys.argv, python=sys.version,
                  torch=torch.__version__, centers=CENTERS.tolist(), weights=WEIGHTS.tolist(),
                  sigma=SIGMA, revision=subprocess.check_output(['git','rev-parse','HEAD'], text=True).strip())
    save(out, 'config.json', config)
    generator = torch.Generator().manual_seed(args.eval_seed)
    z = torch.randn(args.samples, 2, generator=generator)
    truth = reference(z, 64)
    for steps in (128, 256, 512):
        coarse = truth
        truth = reference(z, steps)
        if rmse(coarse, truth) <= 1e-4:
            break
    check = dict(steps=steps, refinement_rmse=rmse(coarse, truth),
                 detour_rmse=rmse(reference(z, steps, args.amplitude), truth),
                 rare_mass=rare_mass(truth))
    save(out, 'reference.json', check)
    if max(check['refinement_rmse'], check['detour_rmse']) > 1e-4:
        raise RuntimeError('Reference failed convergence check')
    torch.save(truth, out/'truth.pt')
    records = []
    for route, amplitude in [('base', 0.), ('detour', args.amplitude)]:
        for model in ['oracle', 'FM', 'MeanFlow']:
            for seed in ([None] if model == 'oracle' else args.seeds):
                name = f'{route}-{model}-{seed}'
                net, history, seconds = None, [], 0.
                if seed is not None:
                    net, history, seconds = train(args, seed, amplitude, model == 'MeanFlow')
                methods = ['MeanFlow'] if model == 'MeanFlow' else ['Euler', 'midpoint']
                rows, paths = evaluate(net, amplitude, methods, z, truth)
                torch.save(dict(paths=paths, weights=net.state_dict() if net else None,
                                training_mse=history), out/f'{name}.pt')
                records.extend(dict(route=route, model=model, seed=seed, seconds=seconds, **row)
                               for row in rows)
                save(out, 'metrics.json', records)
                print(name, round(seconds, 2), rows[0], flush=True)
    (out/'complete').touch()


if __name__ == '__main__':
    main()
