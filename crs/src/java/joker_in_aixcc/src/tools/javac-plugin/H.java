public class H {
    public static void main(String[] args) {
        Runnable b = new Runnable() {
            @Override
            public void run() {
                Runnable c = new Runnable() {
                    @Override
                    public void run() {

                    }
                };
            }
        };
    }
}