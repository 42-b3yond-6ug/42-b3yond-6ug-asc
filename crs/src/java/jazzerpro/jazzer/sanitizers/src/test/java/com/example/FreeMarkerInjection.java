package com.example;

import com.code_intelligence.jazzer.api.FuzzedDataProvider;
import freemarker.template.Template;

import java.io.StringWriter;

public class FreeMarkerInjection {
    public static void fuzzerTestOneInput(FuzzedDataProvider data) {
        try {
            Template t = new Template("test", data.consumeRemainingAsAsciiString(), null);
            t.setLogTemplateExceptions(false);
            t.process(null, new StringWriter());
        } catch (Exception e) {
            // ignore
        }
    }
}
