#!/usr/bin/env python3
"""
CAS Import Handler for Cpp2 Transpiler
Handles Content Addressable Storage imports as noops while preserving anchor metadata.
"""

import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

class CASImportHandler:
    """
    Handles CAS imports in Cpp2 source code.

    CAS imports like `import <CAS.cppm>;` are treated as noops during transpilation
    but their anchor information is preserved for build system resolution.
    """

    def __init__(self):
        # Pattern to match CAS imports: import <anchor.cppm>;
        self.cas_import_pattern = re.compile(
            r'^(\s*)import\s+<([^>]+\.cppm)>\s*;\s*(?://.*)?$',
            re.MULTILINE
        )

        # Pattern to match markdown documentation: //! markdown content
        self.markdown_doc_pattern = re.compile(
            r'^(\s*)//!\s*(.*?)$',
            re.MULTILINE
        )

        # Collected CAS anchors for metadata
        self.cas_anchors: List[str] = []
        # Collected markdown lines for comment ring
        self.markdown_docs: List[str] = []

    def process_cpp2_source(self, source_code: str) -> Tuple[str, List[str], List[str]]:
        """
        Process Cpp2 source code to handle CAS imports and markdown documentation.

        Args:
            source_code: The original Cpp2 source

        Returns:
            Tuple of (processed_source, cas_anchors, markdown_docs)
            - processed_source: Source with CAS imports and markdown converted to noops
            - cas_anchors: List of CAS anchors found
            - markdown_docs: List of markdown documentation lines
        """
        self.cas_anchors.clear()
        self.markdown_docs.clear()

        def replace_cas_import(match):
            indent = match.group(1)
            anchor = match.group(2)

            # Store anchor for metadata
            self.cas_anchors.append(anchor)

            # Convert to noop comment with metadata
            return f"{indent}// CAS_ANCHOR: {anchor} (noop import)"

        def replace_markdown_doc(match):
            indent = match.group(1)
            markdown_content = match.group(2)

            # Store markdown for comment ring
            self.markdown_docs.append(markdown_content.strip())

            # Convert to comment ring noop
            return f"{indent}// MARKDOWN_DOC_NOOP: {markdown_content}"

        # Replace CAS imports with noop comments
        processed_source = self.cas_import_pattern.sub(replace_cas_import, source_code)

        # Replace markdown documentation with comment ring noops
        processed_source = self.markdown_doc_pattern.sub(replace_markdown_doc, processed_source)

        return processed_source, self.cas_anchors.copy(), self.markdown_docs.copy()

    def generate_cas_metadata(self, anchors: List[str], markdown_docs: List[str]) -> str:
        """Generate CAS metadata for build system with markdown hash."""
        metadata_lines = []

        if anchors:
            metadata_lines.extend([
                "// CAS_METADATA_BEGIN",
                "// Content Addressable Storage anchors used in this translation unit:"
            ])

            for anchor in anchors:
                metadata_lines.append(f"// CAS_ANCHOR_REFERENCE: {anchor}")

            metadata_lines.extend([
                "// Note: CAS imports are noop during compilation",
                "// Build system should resolve anchors to actual content"
            ])

        if markdown_docs:
            # Generate CAS hash from trimmed markdown lines
            trimmed_lines = [line.strip() for line in markdown_docs if line.strip()]
            markdown_content = "\n".join(trimmed_lines)

            # Simple hash for demonstration (in real implementation, use SHA-256)
            import hashlib
            markdown_hash = hashlib.sha256(markdown_content.encode('utf-8')).hexdigest()[:16]

            if not anchors:
                metadata_lines.append("// CAS_METADATA_BEGIN")

            metadata_lines.extend([
                "// MARKDOWN_CAS_HASH: " + markdown_hash,
                f"// MARKDOWN_LINES_COUNT: {len(trimmed_lines)}",
                "// Note: Markdown documentation converted to CAS byte hash"
            ])

        if anchors or markdown_docs:
            metadata_lines.extend([
                "// CAS_METADATA_END",
                ""
            ])

        return "\n".join(metadata_lines)

def transpile_with_cas_handling(cpp2_file: Path, output_file: Optional[Path] = None) -> bool:
    """
    Transpile Cpp2 file with CAS import handling.

    Args:
        cpp2_file: Path to .cpp2 source file
        output_file: Optional output path (defaults to .cpp)

    Returns:
        True if successful, False otherwise
    """
    if not cpp2_file.exists():
        print(f"Error: {cpp2_file} does not exist")
        return False

    if output_file is None:
        output_file = cpp2_file.with_suffix('.cpp')

    try:
        # Read source
        source_code = cpp2_file.read_text(encoding='utf-8')

        # Process CAS imports and markdown
        handler = CASImportHandler()
        processed_source, cas_anchors, markdown_docs = handler.process_cpp2_source(source_code)

        # Generate CAS metadata with markdown hash
        cas_metadata = handler.generate_cas_metadata(cas_anchors, markdown_docs)

        # Combine metadata and processed source
        final_source = cas_metadata + processed_source

        # Write processed source
        output_file.write_text(final_source, encoding='utf-8')

        # Report results
        if cas_anchors:
            print(f"✓ Processed {len(cas_anchors)} CAS anchors: {', '.join(cas_anchors)}")
            print(f"✓ CAS imports converted to noops")

        if markdown_docs:
            print(f"✓ Processed {len(markdown_docs)} markdown documentation lines")
            print(f"✓ Markdown converted to CAS byte hash")

        print(f"✓ Transpiled {cpp2_file} -> {output_file}")
        return True

    except Exception as e:
        print(f"Error transpiling {cpp2_file}: {e}")
        return False

def test_cas_handler():
    """Test the CAS import handler with sample code."""

    test_source = '''
#include <iostream>
#include <string>

import <CAS.cppm>;          // This should become a noop
import <storage.cppm>;      // Another CAS anchor
import <crypto.cppm>;       // Third CAS anchor

// Regular imports should be preserved
#include <vector>

cas_test: () = {
    std::println("Testing CAS system");

    // Use CAS functionality (resolved at build time)
    cas_store := create_cas_store();
    cas_store.initialize();
}

main: () -> int = {
    cas_test();
    return 0;
}
'''

    handler = CASImportHandler()
    processed, anchors = handler.process_cpp2_source(test_source)

    print("=== CAS Import Handler Test ===")
    print(f"Found CAS anchors: {anchors}")
    print("\n=== Processed Source ===")
    print(processed)
    print("\n=== CAS Metadata ===")
    print(handler.generate_cas_metadata(anchors))

if __name__ == "__main__":
    import sys

    if len(sys.argv) == 1:
        # Run test
        test_cas_handler()
    elif len(sys.argv) >= 2:
        # Process file
        cpp2_file = Path(sys.argv[1])
        output_file = Path(sys.argv[2]) if len(sys.argv) > 2 else None

        success = transpile_with_cas_handling(cpp2_file, output_file)
        sys.exit(0 if success else 1)
    else:
        print("Usage: python cas_import_handler.py [cpp2_file] [output_file]")
        sys.exit(1)