package com.example.agentfixture;

import android.app.Activity;
import android.app.AlertDialog;
import android.graphics.Color;
import android.os.Bundle;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.util.Locale;

public class MainActivity extends Activity {
    private LinearLayout root;
    private TextView title;
    private int padding;

    @Override
    public void onCreate(Bundle state) {
        super.onCreate(state);
        padding = (int) (getResources().getDisplayMetrics().density * 16);
        showHome();
    }

    private TextView label(String value) {
        TextView view = new TextView(this);
        view.setText(value);
        view.setTextSize(18);
        view.setTextColor(Color.DKGRAY);
        view.setPadding(padding, padding, padding, padding);
        return view;
    }

    private Button button(String value, int id, View.OnClickListener listener) {
        Button view = new Button(this);
        view.setText(value);
        view.setId(id);
        view.setOnClickListener(listener);
        return view;
    }

    private void base(String pageTitle) {
        root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(padding, padding, padding, padding);
        title = label(pageTitle);
        title.setTextSize(24);
        title.setTextColor(Color.rgb(23, 58, 115));
        root.addView(title, new LinearLayout.LayoutParams(-1, -2));
        setContentView(root);
    }

    private void showHome() {
        base("Agent Fixture");
        root.addView(label("Deterministic, local-only task fixture"));
        root.addView(button("Open Calculator", R.id.open_calculator, view -> showCalculator()));
        root.addView(button("Open Browser", R.id.open_browser, view -> showBrowser()));
        root.addView(button("Open Notes", R.id.open_notes, view -> showNotes()));
        root.addView(button("Open Long Page", R.id.open_long_page, view -> showLongPage()));
        root.addView(button("Show Dialog", R.id.show_dialog, view -> showDialogPage()));
        root.addView(button("Manual Takeover", R.id.manual_takeover, view -> showTakeover()));
        root.addView(button("Intentional Failure", R.id.intentional_failure, view -> showFailure()));
    }

    private void showCalculator() {
        base("Calculator");
        TextView result = label("Result: 0");
        root.addView(result);
        LinearLayout row = new LinearLayout(this);
        row.setGravity(Gravity.CENTER);
        for (String value : new String[]{"2", "+", "3", "="}) {
            Button key = button(value, View.generateViewId(), view -> {
                if (value.equals("=")) result.setText("Result: 5");
                else result.setText(result.getText() + value);
            });
            row.addView(key, new LinearLayout.LayoutParams(0, -2, 1));
        }
        root.addView(row);
        root.addView(button("Back to Home", View.generateViewId(), view -> showHome()));
    }

    private void showBrowser() {
        base("Browser");
        EditText input = new EditText(this);
        input.setId(R.id.search_input);
        input.setHint("Search keyword");
        input.setSingleLine(true);
        input.setInputType(InputType.TYPE_CLASS_TEXT);
        root.addView(input, new LinearLayout.LayoutParams(-1, -2));
        TextView result = label("No search yet");
        result.setId(R.id.search_result);
        root.addView(button("Search", R.id.search_button, view -> result.setText("Search result for: " + input.getText().toString())));
        root.addView(result);
        root.addView(button("Back to Home", View.generateViewId(), view -> showHome()));
    }

    private void showNotes() {
        base("Notes");
        EditText input = new EditText(this);
        input.setId(R.id.note_text);
        input.setHint("Write a note");
        input.setSingleLine(false);
        root.addView(input, new LinearLayout.LayoutParams(-1, -2));
        TextView status = label("No note saved");
        status.setId(R.id.note_status);
        root.addView(button("Save Note", R.id.save_note, view -> status.setText("Saved note: " + input.getText().toString())));
        root.addView(status);
        root.addView(button("Back to Home", View.generateViewId(), view -> showHome()));
    }

    private void showLongPage() {
        base("Long Page");
        ScrollView scroll = new ScrollView(this);
        scroll.setId(R.id.long_scroll);
        LinearLayout content = new LinearLayout(this);
        content.setOrientation(LinearLayout.VERTICAL);
        for (int i = 1; i <= 30; i++) {
            String text = i == 24 ? "Target phrase: MA_TARGET_24" : String.format(Locale.US, "Long page line %02d", i);
            content.addView(label(text));
        }
        scroll.addView(content);
        root.addView(scroll, new LinearLayout.LayoutParams(-1, 0, 1));
        root.addView(button("Back to Home", View.generateViewId(), view -> showHome()));
    }

    private void showDialogPage() {
        base("Dialog Page");
        root.addView(label("A controlled popup will appear"));
        root.addView(button("Show Confirmation", View.generateViewId(), view -> new AlertDialog.Builder(this)
                .setTitle("Confirm test change")
                .setMessage("This dialog is part of the fixture")
                .setPositiveButton("Confirm", null)
                .setNegativeButton("Cancel", null)
                .show()));
        root.addView(button("Back to Home", View.generateViewId(), view -> showHome()));
    }

    private void showTakeover() {
        base("Manual Takeover");
        root.addView(label("Agent paused. A user may complete this step."));
        root.addView(button("User finished", R.id.takeover_done, view -> {
            title.setText("Manual Takeover Complete");
            ((Button) view).setEnabled(false);
        }));
        root.addView(button("Back to Home", View.generateViewId(), view -> showHome()));
    }

    private void showFailure() {
        base("Failure Recovery");
        root.addView(label("Failure state is visible after the intentional action."));
        root.addView(button("Retry Correctly", View.generateViewId(), view -> title.setText("Recovery succeeded")));
        root.addView(button("Back to Home", View.generateViewId(), view -> showHome()));
    }
}
