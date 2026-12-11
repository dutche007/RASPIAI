# Proguard rules for Buddy Companion

# Kotlin
-keep class kotlin.** { *; }
-keepclassmembers class kotlin.** { *; }
-dontwarn kotlin.**

# Jetpack Compose
-keep class androidx.compose.** { *; }
-keepclassmembers class androidx.compose.** { *; }

# Bluetooth
-keep class android.bluetooth.** { *; }
-keepclassmembers class android.bluetooth.** { *; }

# Serialization (GSON)
-keep class com.google.gson.** { *; }
-keepclassmembers class com.google.gson.** { *; }
-keep class com.pocketbot.companion.data.** { *; }
-keepclassmembers class com.pocketbot.companion.data.** { *; }

# Keep application classes
-keep class com.pocketbot.companion.** { *; }
-keepclassmembers class com.pocketbot.companion.** { *; }

# Keep Parcelable implementations
-keepclassmembers class * implements android.os.Parcelable {
  static android.os.Parcelable$Creator CREATOR;
}

# Keep annotations
-keepattributes *Annotation*
-keepattributes SourceFile,LineNumberTable

# Remove logging
-assumenosideeffects class android.util.Log {
    public static *** d(...);
    public static *** v(...);
    public static *** i(...);
}
