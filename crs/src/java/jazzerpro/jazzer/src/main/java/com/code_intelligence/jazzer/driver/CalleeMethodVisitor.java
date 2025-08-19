package com.code_intelligence.jazzer.driver;

import com.code_intelligence.jazzer.instrumentor.Instrumentor;
import org.objectweb.asm.ClassReader;
import org.objectweb.asm.ClassVisitor;
import org.objectweb.asm.MethodVisitor;

import java.io.IOException;
import java.util.ArrayList;
import java.util.List;

public class CalleeMethodVisitor extends MethodVisitor {
    private List<String[]> callee;

    protected CalleeMethodVisitor(int api, MethodVisitor methodVisitor) {
        super(api, methodVisitor);
        this.callee = new ArrayList<>();
    }

    @Override
    public void visitMethodInsn(int opcode, String owner, String name, String descriptor, boolean isInterface) {
        super.visitMethodInsn(opcode, owner, name, descriptor, isInterface);
        String[] val = new String[] { owner.replace('/', '.'), name };
        callee.add(val);
    }

    @Override
    public void visitEnd() {
        super.visitEnd();

        String fuzzerClassName = callee.stream()
                .filter(val -> val[1].equals("fuzzerTestOneInput"))
                .map(val -> val[0])
                .findFirst()
                .orElse(null);

        if (fuzzerClassName != null) {
            // target class is pov runner
            try {
                ClassReader reader = new ClassReader(fuzzerClassName);
                ClassVisitor cv = new HarnessClassVisitor(Instrumentor.ASM_API_VERSION, fuzzerClassName);
                reader.accept(cv, ClassReader.EXPAND_FRAMES);
            } catch (IOException e) {
                throw new RuntimeException(e);
            }
        } else {
            // target class is fuzzer
            for (String[] val : callee) {
                String calleeClassName = val[0];
                String calleeMethodName = val[1];
                System.out.println("visit callee " + calleeClassName + "." + calleeMethodName);

                try {
                    ClassReader reader = new ClassReader(calleeClassName);
                    ClassVisitor cv = new CalleeClassVisitor(Instrumentor.ASM_API_VERSION, calleeClassName, calleeMethodName);
                    reader.accept(cv, ClassReader.EXPAND_FRAMES);
                } catch (IOException e) {
                    throw new RuntimeException(e);
                }
            }
        }
    }
}
