
from urllib.parse import quote
import webbrowser

from src.pipeline import run_pipeline


def main():
    print("\nC2C Recruitment Automation")
    print("-------------------------")

    roles = [
        "Java Developer",
        "Python Developer",
        "React Developer",
        "Full Stack Developer",
        "Software Developer",
    ]

    for i, role in enumerate(roles, 1):
        print(f"{i}. {role}")

    print("6. Enter custom role")

    choice = input("\nChoose a role (1-6): ").strip()

    if choice in ("1", "2", "3", "4", "5"):
        role = roles[int(choice) - 1]

    elif choice == "6":
        role = input("Enter job role: ").strip()

        if not role:
            print("Invalid role.")
            return
    else:
        print("Invalid choice.")
        return

    # Combine all recruitment keywords into one Boolean search.
    recruitment_terms = ["C2C", "W2", "Bench", "Hotlist"]

    keywords = (
        f'"{role}" AND ('
        + " OR ".join(recruitment_terms)
        + ")"
    )

    url = (
        "https://www.linkedin.com/search/results/content/"
        "?keywords=" + quote(keywords)
    )

    print(f"\nSelected role: {role}")
    print("\nOpening one combined LinkedIn search...")
    print(f"Search keywords: {keywords}")

    webbrowser.open_new_tab(url)

    print("\nLinkedIn search opened in one tab.")
    print("Review posts manually. Collection is not automatic.")

    print("\nPost Input")
    print("----------")
    print("1. Use sample JSON")
    print("2. Enter a JSON/CSV file path")

    option = input("\nChoose (1/2): ").strip()

    try:
        if option == "1":
            run_pipeline()

        elif option == "2":
            path = input("Enter JSON/CSV file path: ").strip()

            if not path:
                print("No file path entered.")
                return

            run_pipeline(path)

        else:
            print("Invalid choice.")
            return

        print("\nPipeline completed.")

    except Exception as error:
        print(f"\nPipeline error: {error}")


if __name__ == "__main__":
    main()
