from __future__ import annotations

import argparse

import gradio as gr

from inference import classify_text


def predict(text: str, model_path: str):
    result = classify_text(text, model_path=model_path)
    scores = result["scores"]
    ranked = [[label, score] for label, score in sorted(scores.items(), key=lambda item: item[1], reverse=True)]
    return result["label"], result["confidence"], ranked


def build_app(default_model_path: str) -> gr.Blocks:
    with gr.Blocks(title="TakeMeter") as demo:
        gr.Markdown(
            "# TakeMeter\n"
            "Classify Hacker News discourse as `analysis`, `hot_take`, `reaction`, or `news`."
        )

        model_path = gr.Textbox(
            label="Model path",
            value=default_model_path,
            placeholder="models/takemeter",
        )
        text = gr.Textbox(
            label="Post or comment",
            lines=6,
            placeholder="Paste a Hacker News post or comment here.",
        )
        run = gr.Button("Classify")

        label = gr.Textbox(label="Predicted label")
        confidence = gr.Number(label="Confidence", precision=4)
        scores = gr.Dataframe(
            headers=["label", "score"],
            datatype=["str", "number"],
            label="All scores",
            interactive=False,
        )

        def handle_submit(text_value: str, model_value: str):
            try:
                predicted_label, predicted_confidence, ranked_scores = predict(
                    text_value, model_value
                )
                return predicted_label, predicted_confidence, ranked_scores
            except Exception as exc:
                return f"Error: {exc}", 0.0, []

        run.click(
            handle_submit,
            inputs=[text, model_path],
            outputs=[label, confidence, scores],
        )

    return demo


def main():
    parser = argparse.ArgumentParser(description="Run the TakeMeter demo app.")
    parser.add_argument(
        "--model-path",
        default="models/takemeter",
        help="Path to a fine-tuned Hugging Face sequence-classification checkpoint.",
    )
    args = parser.parse_args()
    app = build_app(args.model_path)
    app.launch()


if __name__ == "__main__":
    main()
