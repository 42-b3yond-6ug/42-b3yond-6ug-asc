import sys
import re

def add_static_inline_to_functions(code):
    function_pattern = r'^(?!static inline)(\b\w+ \**\w+\s*\([^)]*\))\s*{'
    def prepend_static_inline(match):
        declaration = match.group(1)
        # Checking if the function is 'main', 'harness', or if it already includes "static inline"
        if "main" in declaration or "harness" in declaration or "static inline" in declaration:
            return declaration + " {"
        return 'static inline ' + declaration + " {"

    # Apply the regular expression and modification
    modified_code = re.sub(function_pattern, prepend_static_inline, code, flags=re.MULTILINE)

    return modified_code

def process_file(input_file):
    output_file = input_file.replace('.c', '_inlined.c')
    with open(input_file, 'r') as file:
        original_code = file.read()

    # Modify the code
    modified_code = add_static_inline_to_functions(original_code)

    with open(output_file, 'w') as file:
        file.write(modified_code)

# Check if there is a command line argument
if len(sys.argv) < 2:
    print("Usage: python3 inline.py <filename>")
else:
    process_file(sys.argv[1])
