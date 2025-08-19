package fuzz;

import com.code_intelligence.jazzer.api.FuzzedDataProvider;
import redis.clients.jedis.Jedis;
import java.net.URI;
import java.net.URISyntaxException;

public class Main {
    public static void fuzzerTestOneInput(byte[] data) {
        try {
            Jedis jedis = new Jedis(new URI(new String(data)));
        }
        catch (Exception e) {}
    }
}