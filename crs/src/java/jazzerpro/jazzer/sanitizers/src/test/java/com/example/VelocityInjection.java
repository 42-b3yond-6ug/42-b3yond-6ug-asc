package com.example;

import com.code_intelligence.jazzer.api.FuzzedDataProvider;
import org.apache.velocity.VelocityContext;
import org.apache.velocity.app.VelocityEngine;

import java.io.StringWriter;

public class VelocityInjection {
    static VelocityEngine engine = new VelocityEngine();
    static VelocityContext context = new VelocityContext();

    static {
        engine.init();
    }

    public static void fuzzerTestOneInput(FuzzedDataProvider data) throws Exception {
        String content = data.consumeRemainingAsAsciiString();

        try {
            engine.evaluate(context, new StringWriter(), "test", content);
        } catch (Exception e) {
            // ignore
        }
    }
}