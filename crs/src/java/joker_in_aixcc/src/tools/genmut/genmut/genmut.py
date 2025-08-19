import subprocess
import json
import os
import sys
import re
import time
import random
from openai import OpenAI

client = OpenAI(api_key=os.getenv("LITELLM_KEY"), base_url=os.getenv("AIXCC_LITELLM_HOSTNAME"))
MAX_RETRIES = 8
PADDING = 1
SYSTEM_PROMPT = '''Customizing Grammars
The grammar file is specified in JSON and is shown as a collection of key/value pairs.
Each key represents a grammar token that is surrounded by angle brackets, and the corresponding value of a key is a list of grammar rules.
In the following case, `<START>` has two rules.

```json
{
    "<START>": [["RULE1"], ["RULE2"]]
}
```

For each grammar rule, it consist of a list of strings, which can either stand for a concrete string or a grammar token. (grammar tokens could not be in a same string, e.g. ["<B><C>"] is not allowed, ["<B>","<C>"] is correct)

```json
["<A>", " likes ", "<B>"]
```

Given an input grammar, the grammar mutator constructs a tree representation for each input test case.
The tree is then turned into a concrete input for the target application.

## Sample Grammar

Here is a very simple grammar file:

```json
{
    "<A>": [["I ", "<B>"]],
    "<B>": [["like ", "<C>"]],
    "<C>": [["C"], ["\\u0070"],["\\u0000"]]
}
```

This simple grammar can generate two strings: "I like C" and "I like p(the text of \\u0070)".
IMPORTANT THINGS TO NOTE:
MUST MUST USE INT VALUES TO REPRESENT BOOLEAN VALUES "1"->"true", "0"->"false".
'''
ALLCHARS = [[chr(i)] for i in range(256)]   

def compile_mutator(mutator_path, output_path, id):
    '''
    GRAMMAR_FILENAME = ''.join(random.choices("abcdefghijklmnopqrstuvwxyz", k=10))
    filename = os.path.basename(output_path)
    grammar_move_to = "{}/grammars/{}".format(mutator_path, filename)
    os.system("cp {} {}".format(output_path, grammar_move_to))
    os.system("cd {} && make GRAMMAR_FILE={} GRAMMAR_FILENAME={} -j".format(mutator_path, grammar_move_to, GRAMMAR_FILENAME))
    os.system("rm {}".format(grammar_move_to))
    if not os.path.exists("{}/libgrammarmutator-{}.so".format(mutator_path, GRAMMAR_FILENAME)) or not os.path.exists("{}/grammar_generator-{}".format(mutator_path, GRAMMAR_FILENAME)):
        return False
    else:
        basedir = os.path.dirname(output_path)
        os.system("mv {}/src/libgrammarmutator-{}.so {}".format(mutator_path, GRAMMAR_FILENAME, basedir))
        os.system("mv {}/src/grammar_generator-{} {}".format(mutator_path, GRAMMAR_FILENAME, basedir))
        return True
    '''
    random_string = ''.join(random.choices("abcdefghijklmnopqrstuvwxyz", k=10))
    os.makedirs(f"/tmp/{random_string}/include", exist_ok=True)
    os.makedirs(f"/tmp/{random_string}/src", exist_ok=True)
    os.system("cd {} && python3 grammars/f1_c_gen.py {} /tmp/{}/".format(mutator_path, output_path, random_string))
    if not os.path.exists(f"/tmp/{random_string}/include/f1_c_fuzz.h") or not os.path.exists(f"/tmp/{random_string}/src/f1_c_fuzz.c"):
        os.system(f"rm -rf /tmp/{random_string}/")
        return False
    else:
        os.system(f"rm -rf /tmp/{random_string}/")
        filename = os.path.basename(output_path)
        grammar_move_to = "{}/grammars/{}".format(mutator_path, filename)
        os.system("cp {} {}".format(output_path, grammar_move_to))
        os.system("cd {} && make GRAMMAR_FILE={} ANTLR_JAR_LOCATION=/src/tools/antlr-4.8-complete.jar GRAMMAR_FILENAME={} -j".format(mutator_path, grammar_move_to, id))
        os.system("rm {}".format(grammar_move_to))
        if not os.path.exists("{}/libgrammarmutator-{}.so".format(mutator_path, id)) or not os.path.exists("{}/grammar_generator-{}".format(mutator_path, id)):
            os.system("cd {} && make clean".format(mutator_path))
            return False
        else:
            basedir = os.path.dirname(output_path)
            os.system("mv {}/src/libgrammarmutator-{}.so {}".format(mutator_path, id, basedir))
            os.system("mv {}/src/grammar_generator-{} {}".format(mutator_path, id, basedir))
            os.system("cd {} && make clean".format(mutator_path))
            return True
    
def request_gpt4_api(prompt):
    #MODEL = "claude-3-opus"
    MODEL = random.choice(["claude-3-opus", "oai-gpt-4o"])
    input_prompt = prompt
    response = client.chat.completions.create(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": SYSTEM_PROMPT
            },
            {   
                "role": "user",
                "content": input_prompt
            }
        ]
    )
    return response
            
def remove_empty_strings(grammar_generated):
    recorded_empty_keys = []
    keys = []
    new_grammar = {}
    for key, value in grammar_generated.items():
        new_value = list(value)
        assert re.match("^<([a-zA-Z_][a-zA-Z0-9_]*)>$", key), "Invalid key name"
        recorded_cnt = 0
        for idx, val in enumerate(value):
            for v in val:
                if v == "":
                    new_value[idx].remove(v)
                if len(v) == 1 and ord(v) > 255:
                    new_value[idx].remove(v)
            if len(new_value[idx]) == 0:
                recorded_cnt += 1
        for i in range(recorded_cnt):
            new_value.remove([])
        if len(new_value) == 0:
            recorded_empty_keys.append(key)
            continue
        new_grammar[key] = new_value
        keys.append(key)
    return new_grammar, recorded_empty_keys, keys

def check_and_modify_grammar(grammar_generated):
    if "```json" in grammar_generated:
        grammar_generated = grammar_generated.split("```json")[1]
        end_index = grammar_generated.rfind("```")
        if end_index != -1:
            grammar_generated = grammar_generated[:end_index]
    elif "```" in grammar_generated:
        grammar_generated = grammar_generated.split("```")[1]
        end_index = grammar_generated.rfind("```")
        if end_index != -1:
            grammar_generated = grammar_generated[:end_index]
    else:
        grammar_generated = grammar_generated

    try:
        grammar_generated = grammar_generated.replace("\\\\u", "\\u").replace("\\\\x","\\x")
        grammar_generated = json.loads(grammar_generated)
    except:
        print("Error in parsing the grammar generated")
        return False
    try:
        grammar_generated, recorded_empty_keys, keys = remove_empty_strings(grammar_generated)
    except Exception as e:
        # print e stack trace
        print(e)
        print(grammar_generated)
        return False

    final_grammar = {}
    for key, value in grammar_generated.items():
        if PADDING == 1:
            PADD = False

        new_value = []
        for idx, val in enumerate(value):
            for empty_key in recorded_empty_keys:
                if empty_key in val:
                    value[idx].remove(empty_key)
            if len(value[idx]) == 0:
                continue
            new_val = []
            for v in val:
                pattern = '|'.join(map(re.escape, keys))
                result = list(filter(None, re.split(f'({pattern})', v)))
                if PADDING == 1 and len(result) == 1 and result[0] not in keys:
                    PADD = True
                if len(result) < 1:
                    continue 
                elif len(result) > 1:
                    #assert key != "<START>", "Invalid key name"
                    if key == "<START>":
                        return False
                    new_val.extend(result)
                else:
                    new_val.append(result[0])
            new_value.append(new_val)
        if PADDING == 1 and PADD:   
            new_value.append(["<allchars>"]) 
        if len(new_value) == 0:
            continue
        if key == "<START>":
            final_grammar[key] = value
            continue
        final_grammar[key] = new_value
    if PADDING == 1:   
        final_grammar["<allchar>"] = ALLCHARS
        final_grammar["<allchars>"] = [["<allchar>"]]
    
    return final_grammar
        
def test_protobuf(code, mod, lang, tries=0):
    if mod == 0:
        additional_prompt= ""
    else:
        additional_prompt =  "YOU MUST MUST try to guess the fuzzer input format and expand it deeper. (e.g. if it is a xml, you should expand it to the most detailed xml structure).\n"
    prompt = f"""You are a {lang} program security expert, and you need to analyze the following code STEP BY STEP, first identify what is the fuzzer input (start from fuzzerTestOneInput), then follow the code and identify the input structure to trigger a bug or produce max code coverage, then generate Customizing Grammars file for fuzzer input mutator.
    The related codes are:
    >>>CODE
        {code}
    <<<CODE
    Please identify the structure of the input base on the code, some branch conditions may be related to the input structure, try to make max code coverage.
    {additional_prompt}
    Please only only only output the FULL Customizing Grammars json file, do not output any other information.
    """
    try:
        response = request_gpt4_api(prompt)

    except Exception as e:
        print(e)
        if tries > MAX_RETRIES:
            return -1
        #sleep random time (1-5 seconds)
        time.sleep(random.randint(1,5))
        return test_protobuf(code, mod, lang, tries+1)
        
    if hasattr(response, "choices"):
        return response.choices[0].message.content
    elif hasattr(response, "choices") and 'more information needed' in response.get('messages', []):
        raise Exception("More information needed")
    else:
        return None
 
def gen(harness, output_path, mutator_path, lang, id, tries=0):
    while True:
        protobuf_code = test_protobuf(harness, 0, lang, 0)
        if protobuf_code == -1:
            return False
        res = check_and_modify_grammar(protobuf_code)
        if res == False:
            time.sleep(1)
            continue
        else:
            break
    res = json.dumps(res, indent=4)
    open(output_path, "w").write(res)
    result = compile_mutator(mutator_path, output_path, id)
    #current_path = os.getcwd()
    #os.chdir(mutator_path)
    #os.system("make clean")
    #os.chdir(current_path)
    
    if result:
        print("Successfully generated the grammar mutator")
        return True
    else:
        print("Failed to generate the grammar mutator")
        if tries < MAX_RETRIES:
            return gen(harness, output_path, mutator_path, lang, id, tries+1)
        else:
            # rm the output file
            os.remove(output_path)
            print("Max retries reached")
            return False

if __name__ == "__main__":
    harness_path = sys.argv[1]
    output_path = sys.argv[2]
    mutator_path = sys.argv[3] # The path to the Grammar-Mutator project
    mutator_path = os.path.abspath(mutator_path)
    is_padding = sys.argv[4]
    lang = sys.argv[5]
    id = sys.argv[6]
    if is_padding == "1":
        PADDING = 1
    else:
        PADDING = 0
    harness = open(harness_path, "r").read()
    if gen(harness, output_path, mutator_path, lang, id):
        sys.exit(0)
    else:
        sys.exit(1)
    
    
