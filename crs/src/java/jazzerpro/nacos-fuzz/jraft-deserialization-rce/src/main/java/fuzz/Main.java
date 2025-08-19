package fuzz;

import com.alibaba.nacos.consistency.ProtoMessageUtil;
import com.alibaba.nacos.consistency.cp.RequestProcessor4CP;
import com.alibaba.nacos.consistency.entity.WriteRequest;
import com.alibaba.nacos.core.distributed.ProtocolManager;
import com.alibaba.nacos.core.distributed.raft.JRaftProtocol;
import com.alibaba.nacos.core.distributed.raft.JRaftServer;
import com.alibaba.nacos.core.distributed.raft.NacosClosure;
import com.alibaba.nacos.core.utils.Loggers;
import com.alibaba.nacos.naming.core.v2.service.impl.PersistentClientOperationServiceImpl;
import com.alibaba.nacos.sys.utils.ApplicationUtils;
import com.alipay.sofa.jraft.Closure;
import com.alipay.sofa.jraft.Iterator;
import com.alipay.sofa.jraft.StateMachine;
import com.alipay.sofa.jraft.core.IteratorImpl;
import com.alipay.sofa.jraft.core.IteratorWrapper;
import com.alipay.sofa.jraft.entity.EnumOutter;
import com.alipay.sofa.jraft.entity.LogEntry;
import com.alipay.sofa.jraft.storage.LogManager;
import com.caucho.hessian.io.SerializerFactory;
import org.mockito.MockedStatic;
import org.mockito.Mockito;

import java.lang.reflect.Constructor;
import java.util.ArrayList;
import java.util.List;
import java.util.concurrent.atomic.AtomicLong;
import java.util.logging.Level;
import java.util.logging.Logger;

public class Main {
    public static void fuzzerTestOneInput(byte[] data) {
        Loggers.setLogLevel("core-raft", "OFF");
        Logger.getLogger(SerializerFactory.class.getName()).setLevel(Level.OFF);

        try (MockedStatic<ApplicationUtils> mocked = Mockito.mockStatic(ApplicationUtils.class)) {
            JRaftServer jRaftServer = Mockito.mock(JRaftServer.class);
            JRaftProtocol jRaftProtocol = Mockito.mock(JRaftProtocol.class);
            ProtocolManager protocolManager = Mockito.mock(ProtocolManager.class);

            Mockito.when(protocolManager.getCpProtocol()).thenReturn(jRaftProtocol);
            mocked.when((MockedStatic.Verification) ApplicationUtils.getBean(ProtocolManager.class)).thenReturn(protocolManager);

            PersistentClientOperationServiceImpl impl = new PersistentClientOperationServiceImpl(null);

            NacosClosure closure = new NacosClosure(ProtoMessageUtil.parse(data), null);
            List<Closure> closures = new ArrayList<>();
            closures.add(closure);

            LogManager logManager = Mockito.mock(LogManager.class);
            LogEntry entry = new LogEntry();
            entry.setType(EnumOutter.EntryType.ENTRY_TYPE_DATA);
            Mockito.when(logManager.getEntry(0)).thenReturn(entry);

            IteratorImpl iteratorImpl = new IteratorImpl(null, logManager, closures, 0, -1, 0, new AtomicLong(0));
            Iterator iteratorWrapper = new IteratorWrapper(iteratorImpl);

            Class clazz = Class.forName("com.alibaba.nacos.core.distributed.raft.NacosStateMachine");
            Constructor constructor = clazz.getDeclaredConstructor(JRaftServer.class, RequestProcessor4CP.class);
            constructor.setAccessible(true);
            StateMachine stateMachine = (StateMachine) constructor.newInstance(jRaftServer, impl);
            stateMachine.onApply(iteratorWrapper);
        } catch (Exception e) {
            // ignore
        }
    }

    public static void anotherFuzzerTestOneInput(byte[] data) {
        Loggers.setLogLevel("core-raft", "OFF");
        Logger.getLogger(SerializerFactory.class.getName()).setLevel(Level.OFF);

        try (MockedStatic<ApplicationUtils> mocked = Mockito.mockStatic(ApplicationUtils.class)) {
            JRaftProtocol jRaftProtocol = Mockito.mock(JRaftProtocol.class);
            ProtocolManager protocolManager = Mockito.mock(ProtocolManager.class);

            Mockito.when(protocolManager.getCpProtocol()).thenReturn(jRaftProtocol);
            mocked.when((MockedStatic.Verification) ApplicationUtils.getBean(ProtocolManager.class)).thenReturn(protocolManager);

            WriteRequest request = WriteRequest.parseFrom(data);
            PersistentClientOperationServiceImpl impl = new PersistentClientOperationServiceImpl(null);
            impl.onApply(request);
        } catch (Exception e) {
            // ignore
        }
    }
}
