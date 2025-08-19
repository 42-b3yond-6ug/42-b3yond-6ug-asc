import sys
import re

def add_static_inline_to_functions(code):
    function_pattern = r'^(?!static inline)(\b\w+ \**\w+\s*\([^)]*\))\s*{'

    def prepend_static_inline(match):
        declaration = match.group(1)
        # Skip 'main', 'harness', or already modified lines
        if "main" in declaration or "harness" in declaration or "static inline" in declaration:
            return declaration + " {"
        return 'static inline ' + declaration + " {"

    modified_code = re.sub(function_pattern, prepend_static_inline, code, flags=re.MULTILINE)
    return modified_code

def add_pragma_to_loops(code, unroll_count):
    for_pattern = r'(?m)^\s*for\s*\([^;]*;[^;]*;[^)]*\)\s*{'

    # Function to prepend "#pragma unroll" with the specified count to the 'for' loop
    def prepend_pragma(match):
        return f'#pragma unroll {unroll_count}\n' + match.group(0)

    # Apply 
    modified_code = re.sub(for_pattern, prepend_pragma, code)
    return modified_code

def process_file(input_file, unroll_count):
    output_file = input_file.replace('.c', '_inlined.c')
    with open(input_file, 'r') as file:
        original_code = file.read()

    # Modify the code for static inline functions
    modified_code = add_static_inline_to_functions(original_code)
    modified_code = add_pragma_to_loops(modified_code, unroll_count)

    # Write
    with open(output_file, 'w') as file:
        file.write(modified_code)

# Check
if len(sys.argv) < 3:
    print("Usage: python3 inline_unroll.py <filename> <unroll_count>")
else:
    input_filename = sys.argv[1]
    unroll_count = sys.argv[2]
    process_file(input_filename, unroll_count)
