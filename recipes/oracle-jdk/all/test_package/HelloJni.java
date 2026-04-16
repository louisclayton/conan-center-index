public class HelloJni {
    static {
        System.loadLibrary("hello_jni");
    }

    public native String hello();

    public static void main(String[] args) {
        System.out.println(new HelloJni().hello());
    }
}
