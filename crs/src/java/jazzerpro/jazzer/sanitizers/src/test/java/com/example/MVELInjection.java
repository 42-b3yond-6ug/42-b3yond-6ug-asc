package com.example;

import com.code_intelligence.jazzer.api.FuzzedDataProvider;
import org.mvel2.MVEL;

import java.io.Serializable;

public class MVELInjection {
    public static void fuzzerTestOneInput(FuzzedDataProvider data) {
        String input = data.consumeRemainingAsAsciiString();

        eval(input);
//        compileExpression(input);
    }

    private static void eval(String input) {
        try {
            MVEL.eval(input);
        } catch (Throwable e) {
            // ignore
        }
    }

    private static void compileExpression(String input) {
        try {
            Serializable compiled = MVEL.compileExpression(input);
            MVEL.executeExpression(compiled);
        } catch (Throwable e) {
            // ignore
        }
    }
}
