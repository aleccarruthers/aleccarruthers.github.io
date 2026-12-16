"""Paired trajectory study. Each model contributes both checkpoints."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import shutil
import subprocess
import sys

import torch

from scenic import CENTERS, DIRECTIONS, SIGMA, WEIGHTS, evaluate, reference, rmse, save, train

ROUTES = [*DIRECTIONS, "zigzag"]


def run_route(route, args):
    torch.set_num_threads(1)
    z, truth = torch.load(args.output / "reference.pt", weights_only=True)
    gap = rmse(reference(z, 128, args.amplitude, route=route), truth)
    if gap > 1e-4:
        raise RuntimeError(f"{route} reference drift: {gap}")
    records = []
    for seed in args.seeds:
        def checkpoint(step, net):
            if step not in (args.early, args.steps):
                return
            rows, paths = evaluate(net, args.amplitude, ["MeanFlow"], z, truth)
            torch.save(dict(weights=net.state_dict(), paths=paths),
                       args.output / f"{route}-{seed}-{step}.pt")
            records.extend(dict(route=route, seed=seed, updates=step, **row) for row in rows)

        _, history, seconds = train(args, seed, args.amplitude, True, route, checkpoint)
        torch.save(dict(training_mse=history, seconds=seconds), args.output / f"{route}-{seed}.pt")
        print(route, seed, round(seconds, 2), flush=True)
    save(args.output, f"{route}.json", records)
    return gap, records


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--workers", type=int, default=3)
    args = parser.parse_args()
    args.steps, args.early = (12, 5) if args.smoke else (10000, 3000)
    args.batch = 256
    args.samples = 128 if args.smoke else 4096
    args.seeds = [0] if args.smoke else list(range(5))
    args.amplitude = 1.5
    args.eval_seed = 80001
    torch.set_num_threads(1)
    out = args.output
    out.mkdir(parents=True)
    for script in Path(__file__).parent.glob("*.py"):
        shutil.copy(script, out)
    save(out, "config.json", dict(vars(args), output=str(out), routes=ROUTES, command=sys.argv,
         python=sys.version, torch=torch.__version__, centers=CENTERS.tolist(),
         weights=WEIGHTS.tolist(), sigma=SIGMA,
         revision=subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()))
    z = torch.randn(args.samples, 2, generator=torch.Generator().manual_seed(args.eval_seed))
    truth = reference(z, 128)
    refinement = rmse(reference(z, 64), truth)
    if refinement > 1e-4:
        raise RuntimeError("Reference failed refinement check")
    torch.save((z, truth), out / "reference.pt")
    checks = {"refinement": refinement}
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        jobs = {route: pool.submit(run_route, route, args) for route in ROUTES}
        for route, job in jobs.items():
            checks[route], records = job.result()
            rows.extend(records)
    save(out, "reference.json", checks)
    save(out, "metrics.json", rows)
    (out / "complete").touch()


if __name__ == "__main__":
    main()
