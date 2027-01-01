"""Check the archived harness export and restore its two routes in memory."""

import argparse
from hashlib import sha256
from pathlib import Path

import numpy as np
from pxr import Usd, UsdGeom

from scripts.web_harness_paths import build, parse

SOURCE = "c4447a6878f00e6522fd3ee54b4903b9156ce5d04b2bc061496661cf2ccd8364"
EXPORT = "5551299393b86044a9e58947464c4c374fdee4679947b2d57b2ee1486fdd5d6c"


def routes():
    source = build()
    if sha256(source).hexdigest() != SOURCE:
        raise ValueError("Unexpected harness source")
    doc, data = parse(source)

    def read(index, dtype):
        accessor = doc["accessors"][index]
        view = doc["bufferViews"][accessor["bufferView"]]
        return np.frombuffer(
            data,
            dtype,
            view["byteLength"] // np.dtype(dtype).itemsize,
            view["byteOffset"],
        )

    for mesh in doc["meshes"]:
        (primitive,) = mesh["primitives"]
        if primitive["mode"] == 3:
            points = read(primitive["attributes"]["POSITION"], "<f4").reshape(-1, 3)
            if "indices" in primitive:
                points = points[read(primitive["indices"], "<u2")]
            yield mesh["name"], points


def replay(path):
    if sha256(path.read_bytes()).hexdigest() != EXPORT:
        raise ValueError("Expected the archived harness USDZ")
    stage = Usd.Stage.Open(str(path.resolve()))
    geom = [p for p in stage.Traverse() if p.IsA(UsdGeom.Gprim)]
    if len(geom) != 2 or not all(p.IsA(UsdGeom.Mesh) for p in geom):
        raise ValueError("Expected only two solid blocks")
    assert UsdGeom.GetStageMetersPerUnit(stage) == 1
    cache = UsdGeom.XformCache()
    blocks = {}
    for p in geom:
        xf = cache.GetLocalToWorldTransform(p)
        xyz = (
            np.array([xf.Transform(v) for v in UsdGeom.Mesh(p).GetPointsAttr().Get()])
            * 1000
        )
        blocks[round(xyz[:, 2].mean())] = np.array([xyz.min(0), xyz.max(0)])
    print("Before control:", len(geom), "meshes, no curves")
    stage.SetEditTarget(stage.GetSessionLayer())
    for name, points in routes():
        (parent,) = [p for p in stage.Traverse() if p.GetName() == name]
        assert not parent.GetChildren()
        curve = UsdGeom.BasisCurves.Define(stage, parent.GetPath().AppendChild("Route"))
        curve.CreateTypeAttr("linear")
        curve.CreateWrapAttr("nonperiodic")
        curve.CreateCurveVertexCountsAttr([len(points)])
        curve.CreatePointsAttr(points)
        world = cache.GetLocalToWorldTransform(curve.GetPrim())
        route = (
            np.array([world.Transform(v) for v in curve.GetPointsAttr().Get()]) * 1000
        )
        lower, upper = blocks[round(route[0, 2])]
        # Every segment is axis aligned, so its bounding box is the segment.
        step = np.diff(route, axis=0)
        assert np.all(np.count_nonzero(step, axis=1) == 1)
        lo = np.minimum(route[:-1], route[1:])
        hi = np.maximum(route[:-1], route[1:])
        gap = np.linalg.norm(
            np.maximum(0, np.maximum(lower - hi, lo - upper)), axis=1
        ).min()
        length = np.linalg.norm(step, axis=1).sum()
        np.testing.assert_allclose([length, gap], [170, 10], atol=1e-4, rtol=0)
        print(name, "control length and gap (mm)", length, gap)
    assert sum(p.IsA(UsdGeom.Curves) for p in stage.Traverse()) == 2


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("usdz", type=Path)
    replay(parser.parse_args().usdz)
