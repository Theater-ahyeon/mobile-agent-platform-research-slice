package com.example.runtimeprobe;

import android.accessibilityservice.AccessibilityService;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.accessibility.AccessibilityEvent;
import android.util.Log;
import java.util.ArrayList;
import java.util.List;

public class AgentAccessibilityService extends AccessibilityService {
    private static final String TAG = "AgentRuntimeProbe";
    private static AgentAccessibilityService instance;

    @Override public void onServiceConnected() { instance = this; Log.i(TAG, "CONNECTED"); }
    @Override public void onAccessibilityEvent(AccessibilityEvent event) {
        if (event.getEventType() == AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED) {
            Log.i(TAG, "WINDOW " + event.getPackageName());
        }
    }
    @Override public void onInterrupt() { Log.i(TAG, "INTERRUPTED"); }
    public static boolean tapText(String packageName, String text) {
        if (instance == null || instance.getRootInActiveWindow() == null) return false;
        if (packageName == null || !packageName.contentEquals(instance.getRootInActiveWindow().getPackageName())) return false;
        List<AccessibilityNodeInfo> nodes = instance.getRootInActiveWindow().findAccessibilityNodeInfosByText(text);
        for (AccessibilityNodeInfo node : nodes) {
            if (node.isClickable() && node.isEnabled()) return node.performAction(AccessibilityNodeInfo.ACTION_CLICK);
            AccessibilityNodeInfo parent = node.getParent();
            if (parent != null && parent.isClickable() && parent.isEnabled()) return parent.performAction(AccessibilityNodeInfo.ACTION_CLICK);
        }
        return false;
    }
    public static String dumpSummary() {
        if (instance == null || instance.getRootInActiveWindow() == null) return "DISCONNECTED";
        ArrayList<String> values = new ArrayList<>();
        collect(instance.getRootInActiveWindow(), values);
        return String.join("|", values);
    }
    private static void collect(AccessibilityNodeInfo node, ArrayList<String> values) {
        if (node.getText() != null && node.getText().length() > 0) values.add(String.valueOf(node.getText()));
        for (int i = 0; i < node.getChildCount(); i++) {
            AccessibilityNodeInfo child = node.getChild(i);
            if (child != null) collect(child, values);
        }
    }
}
