// Graph-land projection of cpp2util.h
// Default header representation in MLIR graph format

module {
  // Graph node for cpp2util header
  graph.node @cpp2util_header {
    // Node properties
    name = "cpp2util"
    type = "header"
    language = "cpp"

    // Sub-nodes for types
    graph.node @i8_type {
      name = "i8"
      underlying = "int8_t"
      namespace = "cpp2"
    }

    graph.node @i16_type {
      name = "i16"
      underlying = "int16_t"
      namespace = "cpp2"
    }

    graph.node @i32_type {
      name = "i32"
      underlying = "int32_t"
      namespace = "cpp2"
    }

    graph.node @i64_type {
      name = "i64"
      underlying = "int64_t"
      namespace = "cpp2"
    }

    // Unsigned types
    graph.node @u8_type {
      name = "u8"
      underlying = "uint8_t"
      namespace = "cpp2"
    }

    graph.node @u16_type {
      name = "u16"
      underlying = "uint16_t"
      namespace = "cpp2"
    }

    graph.node @u32_type {
      name = "u32"
      underlying = "uint32_t"
      namespace = "cpp2"
    }

    graph.node @u64_type {
      name = "u64"
      underlying = "uint64_t"
      namespace = "cpp2"
    }

    // Function nodes
    graph.node @starts_with_func {
      name = "starts_with"
      return_type = "bool"
      parameters = [
        {name = "str", type = "const char*"},
        {name = "prefix", type = "const char*"}
      ]
      namespace = "cpp2"
    }

    graph.node @ends_with_func {
      name = "ends_with"
      return_type = "bool"
      parameters = [
        {name = "str", type = "const char*"},
        {name = "suffix", type = "const char*"}
      ]
      namespace = "cpp2"
    }
  }

  // Dependencies
  graph.edge @cpp2util_header -> @i8_type
  graph.edge @cpp2util_header -> @i16_type
  graph.edge @cpp2util_header -> @i32_type
  graph.edge @cpp2util_header -> @i64_type
  graph.edge @cpp2util_header -> @u8_type
  graph.edge @cpp2util_header -> @u16_type
  graph.edge @cpp2util_header -> @u32_type
  graph.edge @cpp2util_header -> @u64_type
  graph.edge @cpp2util_header -> @starts_with_func
  graph.edge @cpp2util_header -> @ends_with_func

  // Include dependencies
  graph.edge @cpp2util_header -> @cstdint_include {
    type = "include"
    file = "<cstdint>"
  }

  graph.edge @cpp2util_header -> @cstddef_include {
    type = "include"
    file = "<cstddef>"
  }

  graph.edge @cpp2util_header -> @cstring_include {
    type = "include"
    file = "<cstring>"
  }
}