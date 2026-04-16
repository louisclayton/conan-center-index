#include <jni.h>
#include <string.h>

JNIEXPORT jstring JNICALL Java_HelloJni_hello(JNIEnv *env, jobject obj) {
    return (*env)->NewStringUTF(env, "Hello from JNI!");
}
