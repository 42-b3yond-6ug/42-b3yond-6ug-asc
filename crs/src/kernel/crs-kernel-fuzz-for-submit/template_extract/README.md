### database
Please update SYZ_QUERY to syz_query binary path in makedb.py and run it. 
```
python3 makedb.py
```
It will generate db files into out/ directory.

### filter
Please update RESULT_PATH to result.json path in filter/makefilter.py and run it. 
```
python3 filter/makefilter.py
```
It will generate filtered.txt into filter/ directory.
If you want to turn off the filter, just remove the filtered.txt file.

### usage
build database and compile all components
```
make 
```
Put the `file` to be tested in the harness directory, and then execute the following command.
```
./run_trace_gen.sh name
```
Then it will generate "out/merged.proto"
