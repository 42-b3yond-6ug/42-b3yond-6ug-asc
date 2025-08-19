package com.example;

import com.code_intelligence.jazzer.api.FuzzedDataProvider;
import ognl.Ognl;
import ognl.OgnlContext;

public class OgnlInjection {
    public static void fuzzerTestOneInput(FuzzedDataProvider data) {
        unsafeOgnl(data.consumeRemainingAsAsciiString());
    }

    private static void unsafeOgnl(String s) {
        try {
            OgnlContext context = new OgnlContext();
            Object expression = Ognl.parseExpression(s);
            Ognl.getValue(expression, context);
//            Ognl.getValue(s, context);
        } catch (Throwable e) {
            // ignore
        }
    }
}
