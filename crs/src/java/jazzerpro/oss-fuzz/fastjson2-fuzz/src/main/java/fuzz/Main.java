package fuzz;

import com.alibaba.fastjson2.JSON;
import com.code_intelligence.jazzer.api.FuzzedDataProvider;

public class Main {
    public static void fuzzerTestOneInput(FuzzedDataProvider data) {
        try {
            JSON.parse(data.consumeRemainingAsString());
        } catch (Exception ignored) {
        }
    }
}

