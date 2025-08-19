package com.example;

import com.code_intelligence.jazzer.api.FuzzedDataProvider;
import org.yaml.snakeyaml.Yaml;


public class YamlDeserialization {
    public static void fuzzerTestOneInput(FuzzedDataProvider data) {
        load(data.consumeRemainingAsString());
//        loadAll(data.consumeRemainingAsString());
    }

    private static void load(String input) {
        try {
            Yaml yaml = new Yaml();
            yaml.load(input);
        } catch (Exception e) {
            // ignore
        }
    }

    private static void loadAll(String input) {
        try {
            Yaml yaml = new Yaml();
            Iterable<Object> iter = yaml.loadAll(input);

            for (Object obj : iter) {
                // do nothing
            }
        } catch (Exception e) {
            // ignore
        }
    }
}
