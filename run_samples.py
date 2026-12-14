from contextlib import redirect_stdout
from datetime import datetime
from io import StringIO
from pathlib import Path

from agent import HelpdeskAgent


OUTPUT_DIR = Path(__file__).resolve().parent / "runs"
OUTPUT_FILE = OUTPUT_DIR / "buoi1.txt"

SAMPLE_QUESTIONS = [
    "Where is my order ORD1001?",
    "Is Dell Monitor 27 inch available?",
    "Where is my order ORD9999?",
]


def main():
    agent = HelpdeskAgent(max_steps=5)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        file.write("TechZone Helpdesk Agent - Lab Buoi 1\n")
        file.write("=" * 60 + "\n")
        file.write(
            f"Execution time: {datetime.now().isoformat(timespec='seconds')}\n"
        )
        file.write("=" * 60 + "\n")

        for index, question in enumerate(SAMPLE_QUESTIONS, start=1):
            file.write(f"\nTEST CASE {index}\n")
            file.write("-" * 60 + "\n")
            file.write(f"Customer: {question}\n\n")

            # Capture Agent execution logs
            execution_log = StringIO()

            try:
                with redirect_stdout(execution_log):
                    response = agent.run(question)

                file.write("[Execution Trace]\n")
                file.write(execution_log.getvalue())

                file.write("\n[Final Response]\n")
                file.write(f"{response}\n")

            except Exception as error:
                file.write("[Execution Error]\n")
                file.write(
                    f"{type(error).__name__}: {error}\n"
                )

            file.write("\n" + "=" * 60 + "\n")

    print(f"Results saved to: {OUTPUT_FILE}")


if __name__ == "__main__":
    main()
