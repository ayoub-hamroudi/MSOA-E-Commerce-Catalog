import java.net.URI;
import java.net.http.*;
import java.time.Duration;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.*;
import java.util.concurrent.locks.LockSupport;

/** Bounded real HTTP load, no CPU burner. Arguments: URL, rps, concurrency, seconds. */
public class HttpLoad {
  static final AtomicLong sent=new AtomicLong(),ok=new AtomicLong(),bad=new AtomicLong(),inflight=new AtomicLong();
  static final ConcurrentLinkedQueue<Long> samples=new ConcurrentLinkedQueue<>();
  static final AtomicBoolean running=new AtomicBoolean(true);
  static long begun;
  static synchronized void report(boolean done) {
    List<Long> lat=new ArrayList<>();Long v;while((v=samples.poll())!=null)lat.add(v);
    Collections.sort(lat);long p50=lat.isEmpty()?0:lat.get((lat.size()-1)/2),p95=lat.isEmpty()?0:lat.get((int)((lat.size()-1)*.95));
    double sec=(System.nanoTime()-begun)/1e9;
    System.out.printf(Locale.ROOT,"{\"elapsed\":%.3f,\"sent\":%d,\"ok\":%d,\"errors\":%d,\"inflight\":%d,\"mean_rps\":%.3f,\"p50_ms\":%.3f,\"p95_ms\":%.3f,\"done\":%s}%n",sec,sent.get(),ok.get(),bad.get(),inflight.get(),ok.get()/Math.max(sec,.001),p50/1e6,p95/1e6,done);
  }
  public static void main(String[] args) throws Exception {
    String url=args[0];double rps=Double.parseDouble(args[1]);int concurrency=Integer.parseInt(args[2]),seconds=Integer.parseInt(args[3]);
    if(!url.startsWith("http://catalog-r01.")||rps<=0||rps>2500||concurrency<1||concurrency>64||seconds<1||seconds>1200)throw new IllegalArgumentException("Unsafe load bounds or target");
    System.setProperty("jdk.httpclient.allowRestrictedHeaders","connection");
    ExecutorService pool=Executors.newFixedThreadPool(8);
    HttpClient client=HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).connectTimeout(Duration.ofSeconds(3)).executor(pool).build();
    HttpRequest request=HttpRequest.newBuilder(URI.create(url)).timeout(Duration.ofSeconds(8)).header("Connection","close").GET().build();
    Semaphore permits=new Semaphore(concurrency);begun=System.nanoTime();
    long end=begun+TimeUnit.SECONDS.toNanos(seconds),step=(long)(1e9/rps),next=begun,last=begun;
    Runtime.getRuntime().addShutdownHook(new Thread(()->{running.set(false);report(true);}));
    while(running.get()&&System.nanoTime()<end) {
      long now=System.nanoTime();
      if(now-last>=TimeUnit.SECONDS.toNanos(5)){report(false);last=now;}
      if(now<next){LockSupport.parkNanos(Math.min(next-now,TimeUnit.MILLISECONDS.toNanos(10)));continue;}
      if(!permits.tryAcquire(10,TimeUnit.MILLISECONDS))continue;
      next=Math.max(next+step,System.nanoTime()-step);long start=System.nanoTime();sent.incrementAndGet();inflight.incrementAndGet();
      client.sendAsync(request,HttpResponse.BodyHandlers.discarding()).whenComplete((response,error)->{
        if(error==null&&response.statusCode()==200)ok.incrementAndGet();else bad.incrementAndGet();
        samples.add(System.nanoTime()-start);inflight.decrementAndGet();permits.release();
      });
    }
    long drain=System.nanoTime()+TimeUnit.SECONDS.toNanos(10);while(inflight.get()>0&&System.nanoTime()<drain)Thread.sleep(25);
    running.set(false);report(true);pool.shutdownNow();
  }
}
