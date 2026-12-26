from src.llm import get_client, model_name


def main():
    client = get_client()
    names = []
    for model in client.models.list():
        if "generateContent" in (model.supported_actions or []):
            names.append(model.name.replace("models/", ""))
    print(f"Models your key can use for text generation ({len(names)}):\n")
    for name in sorted(names):
        print("  " + name)
    print(f"\nCurrently selected: {model_name()}")
    print("To change it, add a line like GEMINI_MODEL=<name> to your .env file.")


if __name__ == "__main__":
    main()
