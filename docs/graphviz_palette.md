GraphViz Color Palette (codec.match clusters)

The REPL command `graph-export <out.dot>` emits DOT with clusters by `kind` and colors each cluster using a small stable palette:

- lightblue
- lightgreen
- khaki
- plum
- lightsalmon
- lightgray
- lightpink
- honeydew

Color is chosen by a simple hash of the kind string: `palette[hash(kind) % palette.size()]`.

Notes
- Nodes are labeled as: `kind: <lexeme prefix> (pos,len)`.
- Edges link sequential matches by their `pos` order (left-to-right).
- Use `dot -Tpng codec_graph.dot -o codec_graph.png` to render.
