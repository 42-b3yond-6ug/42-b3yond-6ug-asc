package fuzz;

import com.code_intelligence.jazzer.api.FuzzedDataProvider;
import org.apache.commons.text.*;

public class Main {
    public static void fuzzerTestOneInput(FuzzedDataProvider data) {
        try {
            final StringSubstitutor interpolator = StringSubstitutor.createInterpolator();
            interpolator.replace(data.consumeAsciiString(20));
        } catch (IllegalArgumentException | ArrayIndexOutOfBoundsException e) { }
    }
}

