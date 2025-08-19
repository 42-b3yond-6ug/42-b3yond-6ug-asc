package com.example;

import com.caucho.hessian.io.Hessian2Input;
import com.caucho.hessian.io.HessianInput;
import com.caucho.hessian.io.SerializerFactory;
import com.code_intelligence.jazzer.api.FuzzedDataProvider;

import java.io.ByteArrayInputStream;
import java.util.logging.Level;
import java.util.logging.Logger;

public class HessianDeserialization {
    public static void fuzzerTestOneInput(FuzzedDataProvider data) throws Exception {
        // disable logging when deserializing
        Logger.getLogger(SerializerFactory.class.getName()).setLevel(Level.OFF);
        Logger.getLogger(com.alibaba.com.caucho.hessian.io.SerializerFactory.class.getName()).setLevel(Level.OFF);

        hessianInput(data.consumeRemainingAsBytes());
//        hessian2Input(data.consumeRemainingAsBytes());
//        dubboHessianInput(data.consumeRemainingAsBytes());
//        dubboHessian2Input(data.consumeRemainingAsBytes());
    }

    private static void hessianInput(byte[] data) {
        try (ByteArrayInputStream bais = new ByteArrayInputStream(data)) {
            HessianInput input = new HessianInput(bais);
            input.readObject();
            input.close();
        } catch (Throwable e) {
            // ignore
        }
    }

    private static void hessian2Input(byte[] data) {
        try (ByteArrayInputStream bais = new ByteArrayInputStream(data)) {
            Hessian2Input input = new Hessian2Input(bais);
            input.readObject();
            input.close();
        } catch (Throwable e) {
            // ignore
        }
    }

    private static void dubboHessianInput(byte[] data) {
        try (ByteArrayInputStream bais = new ByteArrayInputStream(data)) {
            com.alibaba.com.caucho.hessian.io.HessianInput input = new com.alibaba.com.caucho.hessian.io.HessianInput(bais);
            input.readObject();
            input.close();
        } catch (Throwable e) {
            // ignore
        }
    }

    private static void dubboHessian2Input(byte[] data) {
        try (ByteArrayInputStream bais = new ByteArrayInputStream(data)) {
            com.alibaba.com.caucho.hessian.io.Hessian2Input input = new com.alibaba.com.caucho.hessian.io.Hessian2Input(bais);
            input.readObject();
            input.close();
        } catch (Throwable e) {
            // ignore
        }
    }
}
