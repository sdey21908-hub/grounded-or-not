"""Run the example answers against a small tool library's lending policy."""

from checker import check, display

POLICY = """You may borrow hand tools for up to 7 days.
You can renew hand tools once.
You cannot renew power tools.
Safety glasses are free.
A replacement card costs $4.50."""

ANSWERS = {
    "Supported": "You can borrow hand tools for up to seven days. Safety glasses are free of charge.",
    "Unsupported": "You can reserve a drill by phone.",
    "Mixed": "You can renew hand tools once, but you must pay a renewal fee.",
    "Contradiction": "You can renew power tools. A replacement card costs $2.50.",
    "Off topic": "The café next door closes at six.",
}


if __name__ == "__main__":
    print("Tool library policy")
    for number, fact in enumerate(POLICY.splitlines(), start=1):
        print(f"  {number}. {fact}")
    for name, answer in ANSWERS.items():
        print(f"\n{name}")
        display(check(POLICY, answer))

    print("\nOmission (a renewal reply must cover both types of tool)")
    display(check(POLICY, "You can renew hand tools once.", required=[2, 3]))
