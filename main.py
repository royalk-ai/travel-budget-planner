
from drafter import *
from dataclasses import dataclass, field


# Website authorship and description.
set_website_title("Travel Budget Planner")

set_site_information(
    author="Kingsley Royal",
    description="Plan travel expenses and create a personalized "
                "daily spending budget.",
    sources="Drafter documentation, ChatGPT assistance, "
            "and CISC106 course materials.",
    planning=[],
    links=["https://github.com/royalk-ai/travel-budget-planner"]
)

set_website_framed(False)


@dataclass
class Expense:
    """Represent one planned travel expense."""
    name: str
    category: str
    cost: float


@dataclass
class State:
    """Store travel details and expenses between pages."""
    destination: str = ""
    total_budget: float = 0.0
    flight_cost: float = 0.0
    accommodation_cost: float = 0.0
    length_of_stay: int = 1
    exchange_rate: float = 1.0
    currency_name: str = ""
    travel_preference: str = "Balanced"

    # Each State gets its own list of Expense objects.
    expenses: list[Expense] = field(default_factory=list)


# ----------------------------------
# HELPER FUNCTIONS
# ----------------------------------

def remaining_budget(state: State) -> float:
    """Subtract fixed trip costs from the total budget."""
    return (state.total_budget - state.flight_cost
            - state.accommodation_cost)


def daily_budget(state: State) -> float:
    """Calculate daily spending after reserving 10%."""
    return remaining_budget(state) * 0.90 / state.length_of_stay


def money(amount: float) -> str:
    """Format an amount in US dollars."""
    return f"${amount:,.2f}"


def budget_categories(
    state: State
) -> tuple[float, float, float, float]:
    """Divide available money based on spending preferences."""
    remaining = remaining_budget(state)

    if state.travel_preference == "Food":
        food = remaining * 0.50
        transportation = remaining * 0.20
        activities = remaining * 0.20

    elif state.travel_preference == "Activities":
        food = remaining * 0.30
        transportation = remaining * 0.20
        activities = remaining * 0.40

    elif state.travel_preference == "Transportation":
        food = remaining * 0.30
        transportation = remaining * 0.40
        activities = remaining * 0.20

    else:
        food = remaining * 0.40
        transportation = remaining * 0.30
        activities = remaining * 0.20

    savings = remaining * 0.10

    return food, transportation, activities, savings


def total_planned_expenses(state: State) -> float:
    """Add the costs of every planned Expense object."""
    total = 0.0

    for expense in state.expenses:
        total += expense.cost

    return total


def currency_message(state: State) -> str:
    """Display daily spending in USD or the chosen currency."""
    daily = daily_budget(state)

    if state.currency_name == "":
        return "Daily budget: " + money(daily) + " (USD)\n"

    converted = daily * state.exchange_rate
    return (
        f"Daily budget: {converted:,.2f} "
        + state.currency_name + "\n"
        + "Approximately " + money(daily) + " USD\n"
    )


# ----------------------------------
# PAGE 1: HOME
# ----------------------------------

@route
def index(state: State) -> Page:
    """Introduce the travel budgeting website."""
    return Page(state, [
        Header("Travel Budget Planner",
               style_color="darkslateblue"),

        "Welcome to your travel budgeting assistant!\n",
        "Plan your trip and organize your money.\n",

        Header("How It Works", 2),
        "1. Enter your travel information.\n",
        "2. Choose your spending preference.\n",
        "3. Review your daily budget.\n",
        "4. Add planned expenses and view your report.\n",

        Button("Start Planning", "start_planning")
    ])


# ----------------------------------
# PAGE 2: TRIP INPUT
# ----------------------------------

@route
def start_planning(state: State) -> Page:
    """Collect trip details and spending preferences."""
    return Page(state, [
        Header("Enter Your Trip Details",
               style_color="darkslateblue"),

        "Enter all expenses in USD unless otherwise stated.\n",

        Header("Travel Information", 2),
        "Travel Destination:",
        TextBox("destination", state.destination),

        "\nTotal Travel Budget (USD):",
        TextBox("total_budget", state.total_budget, "number"),

        "\nRound-Trip Flight Cost (USD):",
        TextBox("flight_cost", state.flight_cost, "number"),

        "\nTotal Accommodation Cost (USD):",
        TextBox(
            "accommodation_cost",
            state.accommodation_cost,
            "number"
        ),

        "\nLength of Stay (Days):",
        TextBox("length_of_stay", state.length_of_stay, "number"),

        Header("Spending Preference", 2),
        "What do you plan to spend the most money on?",

        SelectBox(
            "travel_preference",
            ["Balanced", "Food", "Activities", "Transportation"],
            state.travel_preference
        ),

        "\nYour choice changes how your money is divided.\n",
        "Emergency savings will always remain at 10%.\n",

        Header("Optional Currency Conversion", 2),
        "Leave these fields blank to use USD only.\n",

        "Exchange Rate (1 USD equals):",
        TextBox(
            "exchange_rate_input",
            str(state.exchange_rate)
            if state.currency_name != "" else ""
        ),

        "\nForeign Currency Code (e.g. JPY):",
        TextBox("currency_name", state.currency_name),

        "\n",
        Button("Calculate Budget", "calculate_budget")
    ])


# ----------------------------------
# ROUTE: CALCULATE BUDGET
# ----------------------------------

@route
def calculate_budget(
    state: State,
    destination: str,
    total_budget: float,
    flight_cost: float,
    accommodation_cost: float,
    length_of_stay: int,
    exchange_rate_input: str,
    currency_name: str,
    travel_preference: str
) -> Page:
    """Validate user inputs and save the travel information."""

    if length_of_stay <= 0:
        return Page(state, [
            Header("Invalid Trip Length"),
            "Your trip must be at least one day.",
            Button("Try Again", "start_planning")
        ])

    if (total_budget < 0 or flight_cost < 0
            or accommodation_cost < 0):
        return Page(state, [
            Header("Invalid Amount"),
            "Budget and costs cannot be negative.",
            Button("Try Again", "start_planning")
        ])

    if flight_cost + accommodation_cost > total_budget:
        return Page(state, [
            Header("Over Budget", style_color="firebrick"),
            "Flight and accommodation exceed your budget.\n",
            change_color(
                bold(
                    "Amount over budget: "
                    + money(flight_cost + accommodation_cost
                            - total_budget)
                ),
                "firebrick"
            ),
            Button("Try Again", "start_planning")
        ])

    if destination.strip() == "":
        return Page(state, [
            Header("Missing Destination"),
            "Please enter a travel destination.",
            Button("Try Again", "start_planning")
        ])

    # USD is used when either currency field is blank.
    rate = 1.0
    currency = currency_name.strip().upper()

    if exchange_rate_input.strip() == "" or currency == "":
        currency = ""
    else:
        # Convert user-entered text to a number safely.
        try:
            rate = float(exchange_rate_input)
        except ValueError:
            return Page(state, [
                Header("Invalid Exchange Rate"),
                "Please enter a valid number for the exchange rate.",
                Button("Try Again", "start_planning")
            ])

        if rate <= 0:
            return Page(state, [
                Header("Invalid Exchange Rate"),
                "The exchange rate must be greater than zero.",
                Button("Try Again", "start_planning")
            ])

    # Save valid trip information in State.
    state.destination = destination
    state.total_budget = total_budget
    state.flight_cost = flight_cost
    state.accommodation_cost = accommodation_cost
    state.length_of_stay = length_of_stay
    state.exchange_rate = rate
    state.currency_name = currency
    state.travel_preference = travel_preference

    # Start a fresh expense plan for the new calculation.
    state.expenses = []

    return results_page(state)


# ----------------------------------
# PAGE 3: BUDGET RESULTS
# ----------------------------------

@route
def results_page(state: State) -> Page:
    """Display the travel budget and personalized categories."""
    remaining = remaining_budget(state)

    food, transportation, activities, savings = budget_categories(state)

    content = [
        Header("Your Travel Budget Results",
               style_color="darkslateblue"),

        "Destination: " + state.destination + "\n",
        "Trip Length: " + str(state.length_of_stay) + " days\n",
        "Spending Preference: " + state.travel_preference + "\n",

        Header("Budget Summary", 2),
        "Total Budget: " + money(state.total_budget) + "\n",
        "Flight: " + money(state.flight_cost) + "\n",
        "Accommodation: " + money(state.accommodation_cost) + "\n",

        bold("Money Available After Fixed Costs: "
             + money(remaining) + "\n"),

        Header("Food Budget", 2,
               style_color="darkslateblue"),
        "Trip Total: " + money(food) + "\n",
        "Daily: " + money(food / state.length_of_stay) + "\n",

        Header("Transportation Budget", 2,
               style_color="darkslateblue"),
        "Trip Total: " + money(transportation) + "\n",
        "Daily: "
        + money(transportation / state.length_of_stay) + "\n",

        Header("Activities Budget", 2,
               style_color="darkslateblue"),
        "Trip Total: " + money(activities) + "\n",
        "Daily: " + money(activities / state.length_of_stay) + "\n",

        Header("Emergency Savings", 2),
        money(savings) + " reserved for unexpected costs.\n",

        Header("Daily Spending Allowance", 2),
        bold(money(daily_budget(state)) + " per day\n"),

        Header("Currency Estimate", 2),
        currency_message(state)
    ]

    if daily_budget(state) < 50:
        content.append(
            change_color(
                bold("Limited Budget: Your daily allowance "
                     "is below $50.\n"),
                "firebrick"
            )
        )

    content.extend([
        Button("Add Expenses", "expenses_page"),
        Button("View Report", "report_page"),
        Button("Edit Trip", "start_planning"),
        Button("Back to Home", "back_to_home")
    ])

    return Page(state, content)


# ----------------------------------
# PAGE 4: ADD EXPENSES
# ----------------------------------

@route
def expenses_page(state: State) -> Page:
    """Allow users to enter planned travel expenses."""
    return Page(state, [
        Header("Add Planned Expenses",
               style_color="darkslateblue"),

        "Add purchases you expect to make during your trip.\n",
        "Enter costs in USD. These expenses count toward "
        "your existing spending budget.\n",

        Header("Expense Details", 2),

        "Expense Name (e.g. Museum Ticket):",
        TextBox("expense_name", ""),

        "\nExpense Category:",
        SelectBox(
            "category",
            ["Food", "Transportation", "Activities"]
        ),

        "\nExpense Cost (USD):",
        TextBox("cost", 0.0, "number"),

        "\n",
        Button("Save Expense", "save_expense")
    ])


# ----------------------------------
# ROUTE: SAVE EXPENSE
# ----------------------------------

@route
def save_expense(
    state: State,
    expense_name: str,
    category: str,
    cost: float
) -> Page:
    """Create and store a planned Expense object."""

    if cost < 0 or expense_name.strip() == "":
        return Page(state, [
            Header("Invalid Expense"),
            "Enter an expense name and a nonnegative cost.",
            Button("Try Again", "expenses_page")
        ])

    new_expense = Expense(expense_name, category, cost)
    state.expenses.append(new_expense)

    return Page(state, [
        Header("Expense Saved!",
               style_color="darkslateblue"),

        "Name: " + expense_name + "\n",
        "Category: " + category + "\n",
        "Cost: " + money(cost) + "\n",

        Button("Add Another Expense", "expenses_page"),
        Button("View Report", "report_page"),
        Button("Back to Results", "results_page")
    ])


# ----------------------------------
# PAGE 5: EXPENSE REPORT
# ----------------------------------

@route
def report_page(state: State) -> Page:
    """Show expenses, remaining funds, and budget warnings."""
    remaining = remaining_budget(state)

    food, transportation, activities, savings = budget_categories(state)

    total_expenses = total_planned_expenses(state)
    spending_budget = remaining - savings
    uncommitted = spending_budget - total_expenses

    content = [
        Header("Your Expense Report",
               style_color="darkslateblue"),

        "Destination: " + state.destination + "\n",
        "Spending Preference: " + state.travel_preference + "\n",

        Header("Fixed Trip Expenses", 2),
        "Flight: " + money(state.flight_cost) + "\n",
        "Accommodation: " + money(state.accommodation_cost) + "\n",

        Header("Spending Category Budgets", 2),
        "Food: " + money(food) + "\n",
        "Transportation: " + money(transportation) + "\n",
        "Activities: " + money(activities) + "\n",
        "Emergency Savings: " + money(savings) + "\n",

        Header("Planned Additional Expenses", 2)
    ]

    if len(state.expenses) == 0:
        content.append("No planned expenses added yet.\n")
    else:
        # Display all previously saved Expense objects.
        for expense in state.expenses:
            content.append(
                expense.name + " (" + expense.category + "): "
                + money(expense.cost) + "\n"
            )

    content.extend([
        Header("Final Budget Summary", 2),
        "Total Travel Budget: "
        + money(state.total_budget) + "\n",

        "Daily Spending Allowance: "
        + money(daily_budget(state)) + "\n",

        "Total Planned Expenses: "
        + money(total_expenses) + "\n",

        "Emergency Reserve: "
        + money(savings) + "\n",

        Header("Remaining Uncommitted Spending Money", 2)
    ])

    # Show an obvious red warning with the amount overspent.
    if uncommitted < 0:
        content.append(
            change_color(
                bold("OVER BUDGET by "
                     + money(abs(uncommitted)) + "\n"),
                "firebrick"
            )
        )
        content.append(
            "Reduce planned expenses or increase your budget.\n"
        )
    else:
        content.append(
            bold(money(uncommitted) + " remaining\n")
        )

    content.extend([
        Button("Add More Expenses", "expenses_page"),
        Button("Back to Results", "results_page"),
        Button("Back to Home", "back_to_home")
    ])

    return Page(state, content)


# ----------------------------------
# RETURN HOME ROUTE
# ----------------------------------

@route
def back_to_home(state: State) -> Page:
    """Return home while preserving current trip details."""
    return index(state)


# ----------------------------------
# UNIT TESTS
# ----------------------------------

def run_tests() -> None:
    """Test calculations, page routes, and expense updates."""
    sample = State(
        destination="Tokyo",
        total_budget=3000.0,
        flight_cost=900.0,
        accommodation_cost=800.0,
        length_of_stay=10,
        exchange_rate=1.0,
        travel_preference="Balanced"
    )

    # Test calculations.
    assert_equal(remaining_budget(sample), 1300.0)
    assert_equal(daily_budget(sample), 117.0)
    assert_equal(money(25.0), "$25.00")
    assert_equal(total_planned_expenses(sample), 0.0)
    assert_equal(
        currency_message(sample),
        "Daily budget: $117.00 (USD)\n"
    )

    food, transport, activities, savings = budget_categories(sample)
    assert_equal((food, transport, activities, savings),
                 (520.0, 390.0, 260.0, 130.0))

    # Test each main page.
    assert_has(index(sample), Button("Start Planning", "start_planning"))
    assert_has(
        start_planning(sample),
        Button("Calculate Budget", "calculate_budget")
    )
    assert_has(results_page(sample), Button("View Report", "report_page"))
    assert_has(expenses_page(sample), Button("Save Expense", "save_expense"))
    assert_has(
        report_page(sample),
        Button("Back to Results", "results_page")
    )
    assert_has(
        back_to_home(sample),
        Button("Start Planning", "start_planning")
    )

    # Test the calculation route with optional currency omitted.
    result = calculate_budget(
        sample, "Tokyo", 3000.0, 900.0, 800.0,
        10, "", "", "Activities"
    )
    assert_equal(result.state.currency_name, "")
    assert_equal(result.state.travel_preference, "Activities")

    # Test invalid trip lengths.
    invalid = calculate_budget(
        State(), "Tokyo", 3000.0, 900.0, 800.0,
        0, "", "", "Balanced"
    )
    assert_has(invalid, Button("Try Again", "start_planning"))

    # Test foreign currency conversion.
    currency_state = State()
    calculate_budget(
        currency_state, "Tokyo", 3000.0, 900.0, 800.0,
        10, "150", "JPY", "Balanced"
    )
    assert_equal(currency_state.exchange_rate, 150.0)
    assert_equal(currency_state.currency_name, "JPY")

    # Test saving an expense.
    saved = save_expense(
        sample, "Museum Ticket", "Activities", 25.0
    )
    assert_equal(len(sample.expenses), 1)
    assert_equal(sample.expenses[0].cost, 25.0)
    assert_equal(total_planned_expenses(sample), 25.0)
    assert_has(saved, Button("View Report", "report_page"))

    # Test invalid expense input.
    bad_expense = save_expense(sample, "", "Food", -5.0)
    assert_has(
        bad_expense,
        Button("Try Again", "expenses_page")
    )

    # Test over-budget warnings in the report.
    sample.expenses.append(Expense("Tour", "Activities", 2000.0))
    assert_has(
        report_page(sample),
        Button("Add More Expenses", "expenses_page")
    )


run_tests()
start_server(State())

