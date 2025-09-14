// Cpp2 MLIR Dialect - Defines IR operations for Cpp2 language constructs
// Enables lowering from Cpp2 AST to executable IR

#ifndef CPP2_DIALECT
#define CPP2_DIALECT

include "mlir/IR/OpBase.td"
include "mlir/IR/AttrTypeBase.td"
include "mlir/Interfaces/SideEffectInterfaces.td"

// Cpp2 Dialect Definition
def Cpp2_Dialect : Dialect {
  let name = "cpp2";
  let summary = "MLIR dialect for Cpp2 language constructs";
  let description = [{
    The Cpp2 dialect provides operations for representing Cpp2-specific
    language features like metaclasses, contracts, and orbit-based patterns.
    It serves as an intermediate representation between Cpp2 AST and
    lower-level MLIR dialects (std, llvm).
  }];
  let cppNamespace = "::mlir::cpp2";
}

// Base class for Cpp2 operations
class Cpp2_Op<string mnemonic, list<Trait> traits = []> :
    Op<Cpp2_Dialect, mnemonic, traits>;

// Cpp2 Types
def Cpp2_MetaclassType : TypeDef<Cpp2_Dialect, "Metaclass"> {
  let summary = "Cpp2 metaclass type";
  let parameters = (ins StringAttr:$className);
}

def Cpp2_ContractType : TypeDef<Cpp2_Dialect, "Contract"> {
  let summary = "Cpp2 contract type for pre/post conditions";
}

// Cpp2 Operations

// Function definition with Cpp2 syntax
def Cpp2_FuncOp : Cpp2_Op<"func", [FunctionLike, IsolatedFromAbove]> {
  let summary = "Cpp2 function with SLSA provenance";
  let description = [{
    Represents a Cpp2 function with contracts and return type deduction.
    Example:
      cpp2.func @main : () -> i32 {
        cpp2.return %0 : i32
      }
  }];

  let arguments = (ins
    SymbolNameAttr:$sym_name,
    FunctionTypeAttr:$type,
    OptionalAttr<FloatAttr>:$confidence,  // Refactored: Orbit confidence attr
    OptionalAttr<StringAttr>:$slsa_origin,  // SLSA: Origin
    OptionalAttr<IntegerAttr>:$slsa_timestamp,  // SLSA: Timestamp
    OptionalAttr<StringAttr>:$slsa_sig  // SLSA: Signature
  );
  let results = (outs AnyTypeList:$results);
  let regions = (region AnyRegion:$body);

  let builders = [
    OpBuilder<(ins "StringRef":$name, "FunctionType":$type,
                  CArg<"ArrayRef<NamedAttribute>", "{}">:$attrs)>
  ];
}

// Metaclass instantiation
def Cpp2_MetaclassOp : Cpp2_Op<"metaclass", [Pure]> {
  let summary = "Instantiate a Cpp2 metaclass";
  let description = [{
    Creates an instance of a Cpp2 metaclass.
    Example:
      %obj = cpp2.metaclass @interface : !cpp2.metaclass<"interface">
  }];

  let arguments = (ins FlatSymbolRefAttr:$metaclass_name);
  let results = (outs Cpp2_MetaclassType:$result);
}

// Contract operations
def Cpp2_PreOp : Cpp2_Op<"pre", [Pure]> {
  let summary = "Cpp2 precondition contract";
  let description = [{
    Defines a precondition that must hold before function execution.
    Example:
      cpp2.pre (%arg > 0) : i1
  }];

  let arguments = (ins I1:$condition);
}

def Cpp2_PostOp : Cpp2_Op<"post", [Pure]> {
  let summary = "Cpp2 postcondition contract";
  let description = [{
    Defines a postcondition that must hold after function execution.
    Example:
      cpp2.post (%result != null) : i1
  }];

  let arguments = (ins I1:$condition);
}

// Orbit pattern operations (for scanner/parser integration)
def Cpp2_OrbitOp : Cpp2_Op<"orbit", [Pure]> {
  let summary = "Orbit-based pattern matching";
  let description = [{
    Represents orbit scanner patterns for lexical analysis.
    Integrates with the orbit table for token recognition.
  }];

  let arguments = (ins
    StringAttr:$pattern,
    I32Attr:$orbit_id
  );
  let results = (outs I1:$matched);
}

// Cpp2 specific control flow
def Cpp2_InspectOp : Cpp2_Op<"inspect", [RecursivelySpeculatable]> {
  let summary = "Cpp2 inspect expression (pattern matching)";
  let description = [{
    Pattern matching construct similar to switch but more powerful.
    Example:
      cpp2.inspect %value {
        cpp2.is %pattern1 : { ... }
        cpp2.is %pattern2 : { ... }
      }
  }];

  let arguments = (ins AnyType:$value);
  let regions = (region VariadicRegion<AnyRegion>:$cases);
}

def Cpp2_IsOp : Cpp2_Op<"is", [HasParent<"InspectOp">]> {
  let summary = "Pattern case in inspect expression";
  let arguments = (ins AnyType:$pattern);
  let regions = (region AnyRegion:$body);
}

// Return operation
def Cpp2_ReturnOp : Cpp2_Op<"return", [Pure, Terminator, HasParent<"FuncOp">]> {
  let summary = "Cpp2 function return";
  let description = [{
    Returns a value from a Cpp2 function.
    Example:
      cpp2.return %value : i32
  }];

  let arguments = (ins Optional<AnyType>:$operand);
}

// Lowering operations for CAS integration
def Cpp2_CASLoadOp : Cpp2_Op<"cas_load", [Pure]> {
  let summary = "Load content from CAS by CID";
  let description = [{
    Loads header or module content from Content-Addressable Storage.
    Example:
      %content = cpp2.cas_load "QmCpp2Util20230913" : !llvm.ptr<i8>
  }];

  let arguments = (ins StringAttr:$cid);
  let results = (outs LLVM_PointerType:$content);
}

// UFCS (Unified Function Call Syntax) support
def Cpp2_UFCSCallOp : Cpp2_Op<"ufcs_call", [Pure]> {
  let summary = "Unified function call syntax";
  let description = [{
    Supports both member and free function call syntax uniformly.
    Example:
      %result = cpp2.ufcs_call @func(%obj, %arg) : (T, U) -> V
  }];

  let arguments = (ins
    FlatSymbolRefAttr:$callee,
    Variadic<AnyType>:$operands
  );
  let results = (outs Optional<AnyType>:$result);
}

// Module and namespace operations
def Cpp2_ModuleOp : Cpp2_Op<"module", [IsolatedFromAbove, SymbolTable]> {
  let summary = "Cpp2 module definition";
  let description = [{
    Defines a Cpp2 module for hermetic compilation.
    Example:
      cpp2.module @std {
        cpp2.export @vector
        cpp2.export @string
      }
  }];

  let arguments = (ins SymbolNameAttr:$sym_name);
  let regions = (region AnyRegion:$body);
}

def Cpp2_ExportOp : Cpp2_Op<"export", [HasParent<"ModuleOp">]> {
  let summary = "Export symbol from module";
  let arguments = (ins FlatSymbolRefAttr:$symbol);
}

// Cpp2 specific type operations
def Cpp2_MoveOp : Cpp2_Op<"move", [Pure]> {
  let summary = "Cpp2 move semantics";
  let description = [{
    Explicit move operation for Cpp2's last-use optimization.
    Example:
      %moved = cpp2.move %value : T
  }];

  let arguments = (ins AnyType:$value);
  let results = (outs AnyType:$result);
}

def Cpp2_ForwardOp : Cpp2_Op<"forward", [Pure]> {
  let summary = "Cpp2 perfect forwarding";
  let description = [{
    Perfect forwarding for template arguments.
    Example:
      %forwarded = cpp2.forward %arg : T
  }];

  let arguments = (ins AnyType:$value);
  let results = (outs AnyType:$result);
}

// Add pattern for lowering
def EchoLoweringPattern : Pass<"basic-orbit-lowering"> {
  // Stub TableGen for pattern
}

// SLSAPattern for lowering
def SLSALoweringPattern : Pass<"slsa-provenance"> {
  // Stub
}

#endif // CPP2_DIALECT