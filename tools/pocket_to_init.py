"""Constantes ONNX (poids) -> initialiseurs, pour que la quantification int8 les trouve."""

import sys
import onnx
from onnx import numpy_helper

m = onnx.load(sys.argv[1])
keep, n = [], 0
for node in m.graph.node:
    if node.op_type == "Constant" and node.attribute and node.attribute[0].name == "value":
        t = node.attribute[0].t
        if numpy_helper.to_array(t).size >= 16:
            t.name = node.output[0]
            m.graph.initializer.append(t)
            n += 1
            continue
    keep.append(node)
del m.graph.node[:]
m.graph.node.extend(keep)
onnx.save(m, sys.argv[2])
print("constantes déplacées", n)
