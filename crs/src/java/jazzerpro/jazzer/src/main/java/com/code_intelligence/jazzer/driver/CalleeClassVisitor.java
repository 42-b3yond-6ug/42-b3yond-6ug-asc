package com.code_intelligence.jazzer.driver;

import com.code_intelligence.jazzer.instrumentor.Instrumentor;
import org.objectweb.asm.ClassVisitor;
import org.objectweb.asm.MethodVisitor;

public class CalleeClassVisitor extends ClassVisitor {
    private String calleeClassName;
    private String calleeMethodName;
    private String calleeSource;

    public CalleeClassVisitor(int api, String calleeClassName, String calleeMethodName) {
        super(api);
        this.calleeClassName = calleeClassName;
        this.calleeMethodName = calleeMethodName;
    }

    @Override
    public void visitSource(String source, String debug) {
        super.visitSource(source, debug);
        this.calleeSource = source;
    }

    @Override
    public MethodVisitor visitMethod(int access, String name, String descriptor, String signature, String[] exceptions) {
        MethodVisitor mv = super.visitMethod(access, name, descriptor, signature, exceptions);

        if (name.equals(calleeMethodName)) {
            return new CalleeDefinitionMethodVisitor(Instrumentor.ASM_API_VERSION, mv, calleeClassName, calleeMethodName, calleeSource);
        } else {
            return mv;
        }
    }
}

