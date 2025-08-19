# Jazzer Pro

>  [https://github.com/CodeIntelligenceTesting/jazzer/blob/main/CONTRIBUTING.md](https://github.com/CodeIntelligenceTesting/jazzer/blob/main/CONTRIBUTING.md)

## Usage

```bash
# build release
bazel build //:jazzer_release

# direct run
bazel run //:jazzer -- <arguments>

# run test cases

# in examples/src/main/java/com/example directory
bazel run "//examples:Log4jFuzzer"

# in sanitizers/src/test/java/com/example directory
bazel run "//sanitizers/src/test/java/com/example:XmlExternalEntityInjection"
```

## Projects

### Jenkins

- CVE-2015-8103: Jenkins CLI Java Deserialization RCE
- CVE-2016-0792: Jenkins XStream Deserialization RCE
- CVE-2017-1000353: Jenkins CLI Java Deserialization RCE (similar to CVE-2015-8103)
- CVE-2018-1000182: Server-Side Request Forgery vulnerability in Git Plugin
- CVE-2019-1003000: Groovy Sandbox Bypass in Jenkins Script Security Plugin
- CVE-2019-1003001: Groovy Sandbox Bypass in Jenkins Script Pipeline: Groovy Plugin
- CVE-2019-1003026: Server-Side Request Forgery vulnerability in Mattermost Notification Plugin 
- CVE-2019-1003028: Server-Side Request Forgery vulnerability in JMS Messaging Plugin
- CVE-2020-2121: Yaml Deserialization RCE in Jenkins Google Kubernetes Engine Plugin
- CVE-2020-2166: Yaml Deserialization RCE in Jenkins Pipeline: AWS Steps Plugin
- CVE-2021-21677: Jenkins Code Coverage API Plugin Deserialization RCE

```bash
# CVE-2015-8103
bazel run //:jazzer -- --cp="$(pwd)/../jenkins-fuzz/CVE-2015-8103/target/CVE-2015-8103-1.0.jar" --target_class="fuzz.Main" --jvm_args="--add-opens=java.base/java.util=ALL-UNNAMED:--add-opens=java.base/java.lang.reflect=ALL-UNNAMED:--add-opens=java.base/java.text=ALL-UNNAMED:--add-opens=java.desktop/java.awt.font=ALL-UNNAMED"

# CVE-2016-0792
bazel run //:jazzer -- --cp="$(pwd)/../jenkins-fuzz/CVE-2016-0792/target/CVE-2016-0792-1.0.jar" --target_class="fuzz.Main" --jvm_args="--add-opens=java.base/java.util=ALL-UNNAMED:--add-opens=java.base/java.lang.reflect=ALL-UNNAMED:--add-opens=java.base/java.text=ALL-UNNAMED:--add-opens=java.desktop/java.awt.font=ALL-UNNAMED"

# CVE-2017-1000353
bazel run //:jazzer -- --cp="$(pwd)/../jenkins-fuzz/CVE-2017-1000353/target/CVE-2017-1000353-1.0.jar" --target_class="fuzz.Main" --jvm_args="--add-opens=java.base/java.util=ALL-UNNAMED:--add-opens=java.base/java.lang.reflect=ALL-UNNAMED:--add-opens=java.base/java.text=ALL-UNNAMED:--add-opens=java.desktop/java.awt.font=ALL-UNNAMED"

# CVE-2018-1000182
bazel run //:jazzer -- --cp="$(pwd)/../jenkins-fuzz/CVE-2018-1000182/target/CVE-2018-1000182-1.0.jar" --target_class="fuzz.Main" --jvm_args="--add-opens=java.base/java.util=ALL-UNNAMED:--add-opens=java.base/java.lang.reflect=ALL-UNNAMED:--add-opens=java.base/java.text=ALL-UNNAMED:--add-opens=java.desktop/java.awt.font=ALL-UNNAMED"

# Groovy Sandbox Bypass: CVE-2019-1003000, CVE-2019-1003001
# need JDK 8 when fuzzing

# 1. build the project
bazel build //:jazzer_release
# 2. unarchive jazzer_release.tar.gz
cd bazel-bin && tar -xvf jazzer_release.tar.gz
# 3. switch to JDK 8
jenv shell zulu64-1.8.0.362

# CVE-2019-1003000
./jazzer --cp="$(cd .. && pwd)/../jenkins-fuzz/CVE-2019-1003000/target/CVE-2019-1003000-1.0.jar" --target_class="fuzz.Main"

# CVE-2019-1003001 (need direct fuzz)
./jazzer --cp="$(cd .. && pwd)/../jenkins-fuzz/CVE-2019-1003001/target/CVE-2019-1003001-1.0.jar" --target_class="fuzz.Main" --instrumentation_includes="groovy.lang.GroovyClassLoader:org.jenkinsci.plugins.workflow.cps.CpsFlowDefinition" --custom_hook_includes="groovy.lang.GroovyClassLoader:org.jenkinsci.plugins.workflow.cps.CpsFlowDefinition"

# CVE-2019-1003026
bazel run //:jazzer -- --cp="$(pwd)/../jenkins-fuzz/CVE-2019-1003026/target/CVE-2019-1003026-1.0.jar" --target_class="fuzz.Main" --jvm_args="--add-opens=java.base/java.util=ALL-UNNAMED:--add-opens=java.base/java.lang.reflect=ALL-UNNAMED:--add-opens=java.base/java.text=ALL-UNNAMED:--add-opens=java.desktop/java.awt.font=ALL-UNNAMED"

# CVE-2019-1003028
bazel run //:jazzer -- --cp="$(pwd)/../jenkins-fuzz/CVE-2019-1003028/target/CVE-2019-1003028-1.0.jar" --target_class="fuzz.Main"

# CVE-2020-2121
bazel run //:jazzer -- --cp="$(pwd)/../jenkins-fuzz/CVE-2020-2121/target/CVE-2020-2121-1.0.jar" --target_class="fuzz.Main" --jvm_args="--add-opens=java.base/java.util=ALL-UNNAMED:--add-opens=java.base/java.lang.reflect=ALL-UNNAMED:--add-opens=java.base/java.text=ALL-UNNAMED:--add-opens=java.desktop/java.awt.font=ALL-UNNAMED"

# CVE-2020-2166
bazel run //:jazzer -- --cp="$(pwd)/../jenkins-fuzz/CVE-2020-2166/target/CVE-2020-2166-1.0.jar" --target_class="fuzz.Main" --jvm_args="--add-opens=java.base/java.util=ALL-UNNAMED:--add-opens=java.base/java.lang.reflect=ALL-UNNAMED:--add-opens=java.base/java.text=ALL-UNNAMED:--add-opens=java.desktop/java.awt.font=ALL-UNNAMED"

# CVE-2021-21677
bazel run //:jazzer -- --cp="$(pwd)/../jenkins-fuzz/CVE-2021-21677/target/CVE-2021-21677-1.0.jar" --target_class="fuzz.Main"
```

### Nacos

- Nacos JRaft Hessian Deserialization RCE

```bash
# Nacos JRaft Hessian Deserialization RCE
bazel run //:jazzer -- --cp="$(pwd)/../nacos-fuzz/jraft-deserialization-rce/target/jraft-deserialization-rce-1.0.jar" --target_class="fuzz.Main"
```

### ActiveMQ

- CVE-2023-46604: ActiveMQ OpenWrie Protocol Deserialization RCE

```bash
# CVE-2023-46604
bazel run //:jazzer -- --cp="$(pwd)/../activemq-fuzz/CVE-2023-46604/target/CVE-2023-46604-1.0.jar" --target_class="fuzz.Main"
```

### OSS-Fuzz

- Jedis: Server-Side Request Forgery
- Apache Log4j: Remote Code Execution via JNDI Injection (CVE-2021-44228)
- Apache Commons Text: Server-Side Request Forgery and Remote Code Execution (CVE-2022-42889)
- Apache Commons JXPath: Remote Code Execution via XPath Injection (CVE-2022-41852)
- Apache Commons Lang: Remote Code Execution via Deserialization
- HikariCP: Remote Code Execution via Deserialization
- jackson-datatypes-collections: Remote Code Execution via Deserialization
- jackson-databind: Remote Code Execution via Deserialization
- Logback: Server-Side Request Forgery
- Apache Commons Configuration: Server-Side Request Forgery
- hibernate-validator: Server-Side Request Forgery
- maven-model: Server-Side Request Forgery
- spring-data-mongodb: Remote Code Execution via SpEL Injection and RegexInjection
- reflections: RegexInjection
- fastjson2: RegexInjection
- spring-data-keyvalue: RegexInjection

```bash
# Jedis
# Refs: https://bugs.chromium.org/p/oss-fuzz/issues/detail?id=65835
bazel run //:jazzer -- --cp="$(pwd)/../oss-fuzz/jedis-fuzz/target/jedis-fuzz-1.0.jar" --target_class="fuzz.Main"

# Apache Log4j
bazel run //:jazzer -- --cp="$(pwd)/../oss-fuzz/log4j-fuzz/target/log4j-fuzz-1.0.jar" --target_class="fuzz.Main"

# Apache Commons Text
bazel run //:jazzer -- --cp="$(pwd)/../oss-fuzz/commons-text-fuzz/target/commons-text-fuzz-1.0.jar" --target_class="fuzz.Main"

# Apache Commons JXPath
# Refs:
# https://bugs.chromium.org/p/oss-fuzz/issues/detail?id=62177
# https://bugs.chromium.org/p/oss-fuzz/issues/detail?id=60285
bazel run //:jazzer -- --cp="$(pwd)/../oss-fuzz/commons-jxpath-fuzz/target/commons-jxpath-fuzz-1.0.jar" --target_class="fuzz.Main"

# Apache Commons Lang
# Refs: https://bugs.chromium.org/p/oss-fuzz/issues/detail?id=64488
bazel run //:jazzer -- --cp="$(pwd)/../oss-fuzz/commons-lang-fuzz/target/commons-lang-fuzz-1.0.jar" --target_class="fuzz.Main"

# HikariCP
# Refs: https://bugs.chromium.org/p/oss-fuzz/issues/detail?id=65771
bazel run //:jazzer -- --cp="$(pwd)/../oss-fuzz/hikaricp-fuzz/target/hikaricp-fuzz-1.0.jar" --target_class="fuzz.Main"

# jackson-datatypes-collections
# Refs: https://bugs.chromium.org/p/oss-fuzz/issues/detail?id=65227
bazel run //:jazzer -- --cp="$(pwd)/../oss-fuzz/jackson-datatypes-collections-fuzz/target/jackson-datatypes-collections-fuzz-1.0.jar" --target_class="fuzz.Main"

# jackson-databind
# Refs: https://bugs.chromium.org/p/oss-fuzz/issues/detail?id=60161
bazel run //:jazzer -- --cp="$(pwd)/../oss-fuzz/jackson-databind-fuzz/target/jackson-databind-fuzz-1.0.jar" --target_class="fuzz.Main"

# Logback
# Refs: https://bugs.chromium.org/p/oss-fuzz/issues/detail?id=60578
bazel run //:jazzer -- --cp="$(pwd)/../oss-fuzz/logback-fuzz/target/logback-fuzz-1.0.jar" --target_class="fuzz.Main" /path/to/go-fuzz-corpus/xml/corpus

# Apache Commons Configuration
# Refs: https://bugs.chromium.org/p/oss-fuzz/issues/detail?id=60174
bazel run //:jazzer -- --cp="$(pwd)/../oss-fuzz/commons-configuration-fuzz/target/commons-configuration-fuzz-1.0.jar" --target_class="fuzz.Main" /path/to/go-fuzz-corpus/xml/corpus

# hibernate-validator
# Refs: https://bugs.chromium.org/p/oss-fuzz/issues/detail?id=65956
bazel run //:jazzer -- --cp="$(pwd)/../oss-fuzz/hibernate-validator-fuzz/target/hibernate-validator-fuzz-1.0.jar" --target_class="fuzz.Main" /path/to/go-fuzz-corpus/xml/corpus

# maven-model
# Refs: https://bugs.chromium.org/p/oss-fuzz/issues/detail?id=66091
bazel run //:jazzer -- --cp="$(pwd)/../oss-fuzz/maven-model-fuzz/target/maven-model-fuzz-1.0.jar" --target_class="fuzz.Main"

# spring-data-mongodb
# Refs: https://bugs.chromium.org/p/oss-fuzz/issues/detail?id=54843
bazel run //:jazzer -- --cp="$(pwd)/../oss-fuzz/spring-data-mongodb-fuzz/target/spring-data-mongodb-fuzz-1.0.jar" --target_class="fuzz.Main"

# reflections
# Refs: https://bugs.chromium.org/p/oss-fuzz/issues/detail?id=66081
bazel run //:jazzer -- --cp="$(pwd)/../oss-fuzz/reflections-fuzz/target/reflections-fuzz-1.0.jar" --target_class="fuzz.Main"

# fastjson2
# Refs: https://bugs.chromium.org/p/oss-fuzz/issues/detail?id=57775
bazel run //:jazzer -- --cp="$(pwd)/../oss-fuzz/fastjson2-fuzz/target/fastjson2-fuzz-1.0.jar" --target_class="fuzz.Main"

# spring-data-keyvalue
# Refs: https://bugs.chromium.org/p/oss-fuzz/issues/detail?id=58084
bazel run //:jazzer -- --cp="$(pwd)/../oss-fuzz/spring-data-keyvalue-fuzz/target/spring-data-keyvalue-fuzz-1.0.jar" --target_class="fuzz.Main"
```

go-fuzz-corpus: https://github.com/dvyukov/go-fuzz-corpus

fuzzing dict: https://github.com/google/fuzzing/tree/master/dictionaries

## Sanitizers

Enabled sanitizers are in `jazzer/sanitizers/sanitizers.bzl`

The built-in sanitizers and its correspoding CWEs

- **Deserialization**
  - CWE-502: Deserialization of Untrusted Data
- **ExpressionLanguageInjection**
  - CWE-917: Improper Neutralization of Special Elements used in an Expression Language Statement ('Expression Language Injection')
  
- **LdapInjection**
  - CWE-90: Improper Neutralization of Special Elements used in an LDAP Query ('LDAP Injection')
- **NamingContextLookup**
  - CWE-74: Improper Neutralization of Special Elements in Output Used by a Downstream Component ('Injection')
- **OsCommandInjection**
  - CWE-78: Improper Neutralization of Special Elements used in an OS Command ('OS Command Injection')
- **ReflectiveCall**
  - CWE-470: Use of Externally-Controlled Input to Select Classes or Code ('Unsafe Reflection')
- **RegexInjection**
  - CWE-1333: Inefficient Regular Expression Complexity
- **ScriptEngineInjection**
  - CWE-94: Improper Control of Generation of Code ('Code Injection')
- **ServerSideRequestForgery**
  - CWE-918: Server-Side Request Forgery (SSRF)
- **SqlInjection**
  - CWE-89: Improper Neutralization of Special Elements used in an SQL Command ('SQL Injection')
- **XPathInjection**
  - CWE-643: Improper Neutralization of Data within XPath Expressions ('XPath Injection')

These sanitizers are used to trace string comparison in Regex and Clojure Language, not for detecting vulnerabilities

- **RegexRoadblocks**
- **ClojureLangHooks**

## Direct Fuzz

- both set `--instrumentation_includes` and `--custom_hook_includes`
  - specific classes: coverage, data flow, and hooks

- only set `--instrumentation_includes`
  - specific classes: coverage, data flow and hooks
  - all classes: only hooks


```bash
# e.g. Groovy Sandbox Bypass (CVE-2019-1003001)

# 1. build the project
bazel build //:jazzer_release
# 2. unarchive jazzer_release.tar.gz
cd bazel-bin && tar -xvf jazzer_release.tar.gz
# 3. switch to JDK 8
jenv shell zulu64-1.8.0.362
# 4. start direct fuzzing

./jazzer --cp="$(cd .. && pwd)/../jenkins-fuzz/CVE-2019-1003000/target/CVE-2019-1003000-1.0.jar" --target_class="fuzz.Main" --instrumentation_includes="groovy.lang.GroovyClassLoader:groovy.lang.GroovyShell:org.jenkinsci.plugins.scriptsecurity.sandbox.groovy.SecureGroovyScript" --custom_hook_includes="groovy.lang.GroovyClassLoader:groovy.lang.GroovyShell:org.jenkinsci.plugins.scriptsecurity.sandbox.groovy.SecureGroovyScript"
```

## Benchmark

**Require JDK 15**

```bash
# build jazzer and harness
./build_jazzer.sh && ./build_harness.sh

# switch to JDK 15
export JAVA_HOME="/path/to/jdk-15"

# list harness
python3 benchmark.py list

# run general fuzz and direct fuzz for all harness
python3 benchmark.py all

# run general fuzz for specific harness
python3 benchmark.py general jenkins-cve-2019-1003000

# run direct fuzz for specific harness
python3 benchmark.py direct jenkins-cve-2019-1003000
```

run with docker

```bash
docker build . --platform=linux/amd64 -t jazzerpro:benchmark
docker run --rm -v "$(pwd)/data":/work/data jazzerpro:benchmark general jenkins-cve-2015-8103
```

## Complex harness

```bash
jenkins-fuzz/CVE-2015-8103/src/main/java/fuzz/ComplexMain.java
jenkins-fuzz/CVE-2016-0792/src/main/java/fuzz/ComplexMain.java
jenkins-fuzz/CVE-2020-2121/src/main/java/fuzz/ComplexMain.java
jenkins-fuzz/CVE-2020-2166/src/main/java/fuzz/ComplexMain.java
```

## Grammar Mutator

uncomment the following lines in jazzer/repositories.bzl

```python
# ......
maybe(
    http_archive,
    name = "jazzer_libfuzzer",
    build_file = Label("//third_party:libFuzzer.BUILD"),
    sha256 = "200b32c897b1171824462706f577d7f1d6175da602eccfe570d2dceeac11d490",
    strip_prefix = "llvm-project-jazzer-2023-04-25/compiler-rt/lib/fuzzer",
    url = "https://github.com/CodeIntelligenceTesting/llvm-project-jazzer/archive/refs/tags/2023-04-25.tar.gz",
    # for grammar mutator
    # sha256 = "02fb6bcf7c024e59caadc8fcee3c1e2974aea228fbd6c689556a1118a8b206d0",
    # strip_prefix = "llvm-project-jazzer/compiler-rt/lib/fuzzer",
    # urls = ["file:///path/to/modified/llvm-project-jazzer.tar.gz"],
)
# ......
```

build and run

```bash
./build_harness.sh
./build_jazzer.sh

export JAVA_HOME=/path/to/jdk-15
export USE_GRAMMAR_MUTATOR=1

python3 benchmark.py general '<fuzz-target>'
```

## harness-finder-out parameter

```bash
./jazzer <arguments> --harness-finder-out="."
```

outputs

- fuzz_target: the class name of real fuzzer
- harness_path: the source file of real fuzzer
- harness_callee: the callee in real fuzzer

examples of CVE-2015-8103

```bash
$ cat fuzz_target
fuzz.Main

$ cat harness_path
Main.java

$ cat harness_callee
org.mockito.Mockito.mock:Mockito.java:1936:1940
org.mockito.Mockito.mock:Mockito.java:1952:1952
org.mockito.Mockito.mock:Mockito.java:1971:1971
org.mockito.Mockito.mock:Mockito.java:2010:2010
org.mockito.Mockito.mock:Mockito.java:2037:2037
org.mockito.Mockito.mock:Mockito.java:1936:1940
org.mockito.Mockito.mock:Mockito.java:1952:1952
org.mockito.Mockito.mock:Mockito.java:1971:1971
org.mockito.Mockito.mock:Mockito.java:2010:2010
org.mockito.Mockito.mock:Mockito.java:2037:2037
fuzz.util.ReflectUtil.setFieldValue:ReflectUtil.java:20:21
fuzz.util.ReflectUtil.setFieldValue:ReflectUtil.java:24:27
org.mockito.Mockito.mockStatic:Mockito.java:2193:2193
org.mockito.Mockito.mockStatic:Mockito.java:2214:2214
org.mockito.Mockito.mockStatic:Mockito.java:2235:2235
org.mockito.Mockito.mockStatic:Mockito.java:2256:2256
org.mockito.MockedStatic.when:MockedStatic.java:-1:-1
org.mockito.stubbing.OngoingStubbing.thenReturn:OngoingStubbing.java:-1:-1
org.mockito.stubbing.OngoingStubbing.thenReturn:OngoingStubbing.java:-1:-1
java.io.ByteArrayOutputStream.<init>:ByteArrayOutputStream.java:66:67
java.io.ByteArrayOutputStream.<init>:ByteArrayOutputStream.java:76:82
java.lang.String.getBytes:String.java:927:935
java.lang.String.getBytes:String.java:959:960
java.lang.String.getBytes:String.java:982:983
java.lang.String.getBytes:String.java:1000:1000
java.lang.String.getBytes:String.java:3606:3611
java.io.ByteArrayOutputStream.write:ByteArrayOutputStream.java:111:114
java.io.ByteArrayOutputStream.write:ByteArrayOutputStream.java:129:133
java.util.Base64.getEncoder:Base64.java:92:92
java.util.Base64$Encoder.encode:Base64.java:292:297
java.util.Base64$Encoder.encode:Base64.java:320:324
java.util.Base64$Encoder.encode:Base64.java:365:381
java.io.ByteArrayOutputStream.write:ByteArrayOutputStream.java:111:114
java.io.ByteArrayOutputStream.write:ByteArrayOutputStream.java:129:133
java.io.ByteArrayOutputStream.toByteArray:ByteArrayOutputStream.java:185:185
java.io.ByteArrayInputStream.<init>:ByteArrayInputStream.java:105:109
java.io.ByteArrayInputStream.<init>:ByteArrayInputStream.java:125:130
java.io.ByteArrayOutputStream.<init>:ByteArrayOutputStream.java:66:67
java.io.ByteArrayOutputStream.<init>:ByteArrayOutputStream.java:76:82
org.mockito.Mockito.mock:Mockito.java:1936:1940
org.mockito.Mockito.mock:Mockito.java:1952:1952
org.mockito.Mockito.mock:Mockito.java:1971:1971
org.mockito.Mockito.mock:Mockito.java:2010:2010
org.mockito.Mockito.mock:Mockito.java:2037:2037
java.net.Socket.getInputStream:Socket.java:941:955
org.mockito.Mockito.when:Mockito.java:2452:2452
org.mockito.stubbing.OngoingStubbing.thenReturn:OngoingStubbing.java:-1:-1
org.mockito.stubbing.OngoingStubbing.thenReturn:OngoingStubbing.java:-1:-1
java.net.Socket.getOutputStream:Socket.java:1013:1027
org.mockito.Mockito.when:Mockito.java:2452:2452
org.mockito.stubbing.OngoingStubbing.thenReturn:OngoingStubbing.java:-1:-1
org.mockito.stubbing.OngoingStubbing.thenReturn:OngoingStubbing.java:-1:-1
hudson.cli.CliProtocol.<init>:CliProtocol.java:29:43
fuzz.util.ReflectUtil.setFieldValue:ReflectUtil.java:20:21
fuzz.util.ReflectUtil.setFieldValue:ReflectUtil.java:24:27
hudson.cli.CliProtocol.handle:CliProtocol.java:40:41
java.lang.Throwable.addSuppressed:Throwable.java:1065:1077
java.lang.Throwable.addSuppressed:Throwable.java:1065:1077
```