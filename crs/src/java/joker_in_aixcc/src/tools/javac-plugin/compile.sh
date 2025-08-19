#!/bin/bash

./cleanup.sh

javac --add-exports jdk.compiler/com.sun.tools.javac.util=ALL-UNNAMED --add-exports jdk.compiler/com.sun.tools.javac.api=ALL-UNNAMED --add-exports jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED DemoJavacPlugin.java
mkdir -p META-INF/services
echo "DemoJavacPlugin" > META-INF/services/com.sun.source.util.Plugin
jar cvf DemoJavacPlugin.jar DemoJavacPlugin*.class META-INF/services/com.sun.source.util.Plugin
