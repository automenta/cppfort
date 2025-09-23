#!/usr/bin/env python3
"""
Safe Editing Prompts with Warnings and Constraints
Based on 2025 LLM safety best practices and sed documentation
"""

class SafeEditingPrompts:
    """Strong prompts with safety constraints and warnings for code editing"""

    def __init__(self):
        self.prompts = {
            "coordinate_editing": {
                "template": """⚠️  CRITICAL SAFETY CONSTRAINTS ⚠️

You are editing code files. Follow these MANDATORY rules:

🚫 NEVER use global regex replacements without line numbers
🚫 NEVER use sed 's/pattern/replacement/g' without line addressing
🚫 NEVER edit more than 500 lines at once
✅ ALWAYS use line numbers: sed '15s/old/new/'
✅ ALWAYS use ranges: sed '10,20s/old/new/'
✅ ALWAYS use cat -n to show line numbers first

TASK: Edit line {line_number} only in {filename}
Change: '{old_text}' → '{new_text}'

REQUIRED FORMAT:
1. cat -n {filename} | sed -n '{start_line},{end_line}p'  # Show context
2. sed -i.bak '{line_number}s/{old_text}/{new_text}/' {filename}  # Edit with backup

EXAMPLE RESPONSE:
```bash
# Step 1: Show context (lines around target)
cat -n file.cpp | sed -n '13,17p'

# Step 2: Make precise edit with backup
sed -i.bak '15s/foo/bar/' file.cpp
```

⚠️  VERIFY: Line number {line_number} exists before editing!
""",

                "demonstration": """
SAFE EDIT DEMONSTRATION:

❌ DANGEROUS (global replacement):
sed 's/old/new/g' file.cpp  # Could change unintended lines!

✅ SAFE (coordinate-based):
sed '42s/old/new/' file.cpp  # Only line 42

❌ DANGEROUS (broad range):
sed '1,$s/old/new/g' file.cpp  # Entire file!

✅ SAFE (limited range):
sed '40,45s/old/new/' file.cpp  # Only lines 40-45

BACKUP SAFETY:
sed -i.bak '42s/old/new/' file.cpp  # Creates file.cpp.bak
"""
            },

            "file_inspection": {
                "template": """⚠️  FILE INSPECTION SAFETY RULES ⚠️

CONSTRAINTS:
- Maximum 500 lines output
- Use line numbers always
- Show specific ranges only

TASK: Inspect {filename} around line {target_line}

REQUIRED COMMANDS:
```bash
# Show file structure (first 20 lines)
cat -n {filename} | head -20

# Show target area (±10 lines around target)
cat -n {filename} | sed -n '{start_range},{end_range}p'

# Count total lines (safety check)
wc -l {filename}
```

⚠️  If file >500 lines, show ranges only, never entire file!
""",

                "safety_check": """
BEFORE ANY EDIT:
1. wc -l filename  # Check file size
2. cat -n filename | grep -n "pattern"  # Find exact locations
3. NEVER proceed if >500 lines affected
"""
            },

            "pattern_search": {
                "template": """⚠️  PATTERN SEARCH SAFETY PROTOCOL ⚠️

CONSTRAINTS:
- Limit results to max 10 matches
- Always show line numbers
- No broad regex patterns

TASK: Find '{pattern}' in {filename}

SAFE SEARCH COMMANDS:
```bash
# Limited search with line numbers
grep -n --max-count=10 '{pattern}' {filename}

# Context search (2 lines before/after)
grep -n -B2 -A2 --max-count=5 '{pattern}' {filename}

# Count matches first (safety check)
grep -c '{pattern}' {filename}
```

⚠️  WARNING THRESHOLDS:
- >100 matches: Pattern too broad, refine search
- >500 lines affected: STOP - manual review required

EXAMPLE OUTPUT:
```
42:    int foo = bar;     # Line 42 contains pattern
97:    foo_function();    # Line 97 contains pattern
156:   return foo;        # Line 156 contains pattern
```
""",

                "regex_safety": """
REGEX SAFETY LEVELS:

🟢 SAFE PATTERNS:
- Exact strings: 'foo'
- Word boundaries: '\\bfoo\\b'
- Line anchors: '^foo' or 'foo$'

🟡 CAUTION PATTERNS:
- Character classes: '[a-z]+'
- Quantifiers: 'foo.*bar'

🔴 DANGEROUS PATTERNS:
- '.*' (matches everything)
- '.+' (greedy matching)
- Global modifiers without line limits
"""
            }
        }

    def get_prompt(self, prompt_type: str, **kwargs) -> str:
        """Get a safety prompt with warnings"""
        if prompt_type not in self.prompts:
            return "❌ Unknown prompt type"

        prompt_data = self.prompts[prompt_type]
        base_prompt = prompt_data["template"].format(**kwargs)

        if "demonstration" in prompt_data:
            base_prompt += "\n\n" + prompt_data["demonstration"]

        return base_prompt

    def validate_edit_request(self, line_number: int, filename: str) -> dict:
        """Validate edit request against safety constraints"""

        warnings = []

        if line_number <= 0:
            warnings.append("❌ Line number must be positive")

        if line_number > 500:
            warnings.append("⚠️  Line number >500 - verify file size first")

        if not filename.endswith(('.cpp', '.h', '.py', '.js', '.ts')):
            warnings.append("⚠️  Unusual file extension - proceed with caution")

        return {
            "safe": len(warnings) == 0,
            "warnings": warnings,
            "recommended_check": f"cat -n {filename} | wc -l"
        }

def create_tool_prompt_for_model(model_name: str, task: str) -> str:
    """Create model-specific prompt with appropriate warnings"""

    prompts = SafeEditingPrompts()

    # Stricter prompts for free/untested models
    if "free" in model_name or model_name.startswith(("grok", "deepseek", "glm")):
        safety_level = "MAXIMUM"
        constraint_text = """
🚨 MAXIMUM SAFETY MODE 🚨
- Line edits only (no ranges >10 lines)
- Mandatory backup files (.bak)
- Coordinate verification required
- Global regex FORBIDDEN
"""
    else:
        safety_level = "STANDARD"
        constraint_text = """
⚠️  STANDARD SAFETY MODE
- Coordinate-based editing required
- Backup recommended
- Verify line numbers
"""

    return f"""
{constraint_text}

SAFETY LEVEL: {safety_level}
MODEL: {model_name}
TASK: {task}

{prompts.get_prompt("coordinate_editing",
                   line_number="[LINE]",
                   filename="[FILE]",
                   old_text="[OLD]",
                   new_text="[NEW]",
                   start_line="[START]",
                   end_line="[END]")}
"""

if __name__ == "__main__":
    # Demo the prompts
    prompts = SafeEditingPrompts()

    # Show coordinate editing prompt
    edit_prompt = prompts.get_prompt("coordinate_editing",
                                   line_number=42,
                                   filename="test.cpp",
                                   old_text="foo",
                                   new_text="bar",
                                   start_line=40,
                                   end_line=45)

    print("=== COORDINATE EDITING PROMPT ===")
    print(edit_prompt)

    # Show model-specific prompt
    print("\n=== MODEL-SPECIFIC PROMPT ===")
    model_prompt = create_tool_prompt_for_model("grok_4_fast_free", "Edit variable name")
    print(model_prompt)