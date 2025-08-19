package com.code_intelligence.jazzer.driver;

import com.code_intelligence.jazzer.instrumentor.Instrumentor;
import org.objectweb.asm.ClassVisitor;
import org.objectweb.asm.MethodVisitor;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Paths;

public class HarnessClassVisitor extends ClassVisitor {
    private String className;

    public HarnessClassVisitor(int api, String className) {
        super(api);
        this.className = className;
    }

    @Override
    public void visitSource(String source, String debug) {
        super.visitSource(source, debug);

        try {
            Files.write(Paths.get(Opt.harnessFinderOut.get(), "fuzz_target"), className.getBytes());
            Files.write(Paths.get(Opt.harnessFinderOut.get(), "harness_path"), source.getBytes());
        } catch (IOException e) {
            throw new RuntimeException(e);
        }
    }

    @Override
    public MethodVisitor visitMethod(int access, String name, String descriptor, String signature, String[] exceptions) {
        MethodVisitor mv = super.visitMethod(access, name, descriptor, signature, exceptions);
        System.out.println("visit method def " + className + "." + name);
        return new CalleeMethodVisitor(Instrumentor.ASM_API_VERSION, mv);
    }
}
