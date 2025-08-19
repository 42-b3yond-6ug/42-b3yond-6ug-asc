#!/bin/bash

NEW_JAVA_TOOL_OPTIONS="--add-exports=jdk.compiler/com.sun.tools.javac.api=ALL-UNNAMED \
--add-exports=jdk.compiler/com.sun.tools.javac.code=ALL-UNNAMED \
--add-exports=jdk.compiler/com.sun.tools.javac.file=ALL-UNNAMED \
--add-exports=jdk.compiler/com.sun.tools.javac.main=ALL-UNNAMED \
--add-exports=jdk.compiler/com.sun.tools.javac.model=ALL-UNNAMED \
--add-exports=jdk.compiler/com.sun.tools.javac.processing=ALL-UNNAMED \
--add-exports=jdk.compiler/com.sun.tools.javac.tree=ALL-UNNAMED \
--add-exports=jdk.compiler/com.sun.tools.javac.util=ALL-UNNAMED \
--add-opens=jdk.compiler/com.sun.tools.javac.comp=ALL-UNNAMED"

if [ -z "$JAVA_TOOL_OPTIONS" ]; then
    export JAVA_TOOL_OPTIONS="$NEW_JAVA_TOOL_OPTIONS"
else
    export JAVA_TOOL_OPTIONS="$JAVA_TOOL_OPTIONS $NEW_JAVA_TOOL_OPTIONS"
fi

javac -cp DemoJavacPlugin.jar -Xplugin:DemoJavacPlugin H*.java

