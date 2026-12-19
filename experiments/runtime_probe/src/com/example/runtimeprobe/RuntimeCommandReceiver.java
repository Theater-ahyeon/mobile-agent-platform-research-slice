package com.example.runtimeprobe;

import android.content.BroadcastReceiver;
import android.content.Context;
import android.content.Intent;
import android.util.Log;
import android.os.Process;

public class RuntimeCommandReceiver extends BroadcastReceiver {
    @Override public void onReceive(Context context, Intent intent) {
        if (getSentFromUid() != -1 && getSentFromUid() != Process.SHELL_UID && getSentFromUid() != Process.myUid()) {
            Log.w("AgentRuntimeProbe", "REJECTED_SENDER " + getSentFromUid());
            return;
        }
        String action = intent.getAction();
        if ("com.example.agent.RUNTIME_TAP".equals(action)) {
            boolean ok = AgentAccessibilityService.tapText(intent.getStringExtra("package"), intent.getStringExtra("text"));
            Log.i("AgentRuntimeProbe", "TAP_RESULT " + ok);
        } else if ("com.example.agent.RUNTIME_OBSERVE".equals(action)) {
            Log.i("AgentRuntimeProbe", "OBSERVE_RESULT " + AgentAccessibilityService.dumpSummary());
        }
    }
}
