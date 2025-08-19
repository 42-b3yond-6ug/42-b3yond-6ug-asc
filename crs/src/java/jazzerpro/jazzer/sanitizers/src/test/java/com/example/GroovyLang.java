package com.example;

import com.code_intelligence.jazzer.api.FuzzedDataProvider;
import groovy.lang.GroovyClassLoader;
import groovy.lang.GroovyShell;

public class GroovyLang {
    public static void fuzzerTestOneInput(FuzzedDataProvider data) {
        String input = data.consumeRemainingAsAsciiString();

        groovyClassLoader(input); // costs 66.88s
//        groovyShell(input); // 116.35s
    }

    private static void groovyClassLoader(String input) {
        try {
            GroovyClassLoader classLoader = new GroovyClassLoader();
            classLoader.parseClass(input);
        } catch (Throwable e) {
            // ignore
        }
    }

    private static void groovyShell(String input) {
        try {
            GroovyShell shell = new GroovyShell();
            shell.evaluate(input);
        } catch (Throwable e) {
            // ignore
        }
    }
}
