package com.code_intelligence.jazzer.driver;

import org.objectweb.asm.Label;
import org.objectweb.asm.MethodVisitor;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.nio.file.StandardOpenOption;

public class CalleeDefinitionMethodVisitor extends MethodVisitor {
    private String calleeClassName;
    private String calleeMethodName;
    private String calleeSource;
    private int startLine = -1;
    private int endLine = -1;

    public CalleeDefinitionMethodVisitor(
            int api,
            MethodVisitor methodVisitor,
            String calleeClassName,
            String calleeMethodName,
            String calleeSource
    ) {
        super(api, methodVisitor);
        this.calleeClassName = calleeClassName;
        this.calleeMethodName = calleeMethodName;
        this.calleeSource = calleeSource;
    }

    @Override
    public void visitLineNumber(int line, Label start) {
        super.visitLineNumber(line, start);
        if (startLine == -1) startLine = line;
        endLine = line;
    }

    @Override
    public void visitEnd() {
        super.visitEnd();

        try {
            Files.write(
                    Paths.get(Opt.harnessFinderOut.get(), "harness_callee"),
                    String.format("%s.%s:%s:%s:%s\n", calleeClassName, calleeMethodName, calleeSource, startLine, endLine).getBytes(),
                    StandardOpenOption.CREATE,
                    StandardOpenOption.APPEND
            );
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
    }
}
