from agent import HelpdeskAgent


def main():
    agent = HelpdeskAgent(max_steps=5)

    print("=" * 50)
    print("          TechZone Helpdesk Agent")
    print("=" * 50)
    print("Enter 'exit' or 'quit' to stop.")

    while True:
        try:
            user_input = input("\nCustomer: ").strip()

            if user_input.lower() in {"exit", "quit"}:
                print("\nGoodbye!")
                break

            if not user_input:
                continue

            response = agent.run(user_input)

            print("\nTechZone Agent:", response)

        except KeyboardInterrupt:
            print("\n\nGoodbye!")
            break

        except Exception as error:
            print(
                f"\n[Error] {type(error).__name__}: {error}"
            )


if __name__ == "__main__":
    main()
