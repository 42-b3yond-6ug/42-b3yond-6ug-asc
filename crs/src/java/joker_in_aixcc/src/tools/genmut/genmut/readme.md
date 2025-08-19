### GenMut

#### generate grammar json using sequence of harnesses and code
```bash
OPENAI_API_KEY=sk-xxx python3 genmut.py ./test/code ./test/output.json ./Grammar-Mutator/ 1 java
```
output will be saved in `./test/`

#### run seed generator
```bash
LD_PRELOAD=$(pwd)/libgrammarmutator-xxx.so ./grammar_generator-xxx ...
```
