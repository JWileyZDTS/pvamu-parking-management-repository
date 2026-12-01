SR_Collins_Parking_Permits = []
import json
from pathlib import Path


DATA_FILE = Path(__file__).with_name("parking_data.json")
PARKING_SPOT_COUNT = 100
MAX_PERMIT_COUNT = 130
SAMPLE_PERMIT_COUNT = MAX_PERMIT_COUNT
RUN_HISTORY_LIMIT = 30
is_legacy_lot = False

if DATA_FILE.exists():
    with DATA_FILE.open("r", encoding="utf-8") as data_file:
        saved_data = json.load(data_file)

    if not isinstance(saved_data, dict):
        raise ValueError("Parking data must be a JSON object.")

    run_history = saved_data.get("run_history", [])
    if not isinstance(run_history, list) or not all(
        isinstance(run, list) and all(isinstance(permit, str) for permit in run)
        for run in run_history
    ):
        raise ValueError("Parking run history has an invalid format.")
    run_history = run_history[-RUN_HISTORY_LIMIT:]

    SR_Collins_Parking_Permits = saved_data.get("permits")
    saved_parking_lot = saved_data.get("parking_lot")
    if (
        not isinstance(SR_Collins_Parking_Permits, list)
        or len(SR_Collins_Parking_Permits) > MAX_PERMIT_COUNT
        or not all(
            permit is None or isinstance(permit, str)
            for permit in SR_Collins_Parking_Permits
        )
    ):
        raise ValueError("Parking data file has an invalid format.")

    is_legacy_lot = (
        isinstance(saved_parking_lot, list)
        and len(saved_parking_lot) == PARKING_SPOT_COUNT
        and all(permit is None or isinstance(permit, str) for permit in saved_parking_lot)
    )
    if is_legacy_lot:
        parking_lot_permits = saved_parking_lot
        parking_lot = [0 if permit is None else 1 for permit in parking_lot_permits]
    else:
        parking_lot = saved_parking_lot
        parking_lot_permits = saved_data.get("parking_lot_permits")
        if (
            not isinstance(parking_lot, list)
            or len(parking_lot) != PARKING_SPOT_COUNT
            or not all(type(occupied) is int and occupied in {0, 1} for occupied in parking_lot)
            or not isinstance(parking_lot_permits, list)
            or len(parking_lot_permits) != PARKING_SPOT_COUNT
            or not all(
                permit is None or isinstance(permit, str)
                for permit in parking_lot_permits
            )
            or not all(
                (occupied == 1) == (permit is not None)
                for occupied, permit in zip(parking_lot, parking_lot_permits)
            )
        ):
            raise ValueError("Parking data file has an invalid format.")
else:
    run_history = []
    SR_Collins_Parking_Permits = [
        f"FILLER_PERMIT_{permit_number:03d}"
        for permit_number in range(1, SAMPLE_PERMIT_COUNT + 1)
    ]
    parking_lot_permits = SR_Collins_Parking_Permits[:PARKING_SPOT_COUNT]
    parking_lot_permits.extend(
        [None] * (PARKING_SPOT_COUNT - len(parking_lot_permits))
    )
    parking_lot = [int(permit is not None) for permit in parking_lot_permits]

open_space_prefix_counts = []


def save_parking_data():
    with DATA_FILE.open("w", encoding="utf-8") as data_file:
        json.dump(
            {
                "permits": SR_Collins_Parking_Permits,
                "parking_lot": parking_lot,
                "parking_lot_permits": parking_lot_permits,
                "run_history": run_history,
            },
            data_file,
            indent=2,
        )

if not DATA_FILE.exists():
    save_parking_data()

if DATA_FILE.exists() and is_legacy_lot:
    save_parking_data()

def rebuild_open_space_prefix_counts():
    open_space_prefix_counts.clear()
    open_count = 0
    for occupied in parking_lot:
        if occupied == 0:
            open_count += 1
        open_space_prefix_counts.append(open_count)


rebuild_open_space_prefix_counts()

run_history.append([])
del run_history[:-RUN_HISTORY_LIMIT]
save_parking_data()


def enter_permits():
    while True:
        open_entry = next(
            (
                index
                for index, permit in enumerate(SR_Collins_Parking_Permits)
                if permit is None
            ),
            None,
        )
        if (
            open_entry is None
            and len(SR_Collins_Parking_Permits) >= MAX_PERMIT_COUNT
        ):
            print(f"The permit array is full ({MAX_PERMIT_COUNT} entries maximum).")
            return

        more_permits = input(
            "Are there more parking permits to enter, Y/N: "
        ).strip().upper()
        if more_permits not in {"Y", "N"}:
            print("Please enter Y or N.")
            continue
        if more_permits == "N":
            break

        if open_entry is None:
            open_entry = len(SR_Collins_Parking_Permits)
            SR_Collins_Parking_Permits.append(
                input(f"Permit {open_entry + 1}: ")
            )
        else:
            SR_Collins_Parking_Permits[open_entry] = input(
                f"Permit {open_entry + 1}: "
            )
        save_parking_data()


def remove_permit():
    selection = input(
        "Enter the permit name or its entry number from the list: "
    ).strip()
    is_permit_recorded = False

    if selection.isdigit():
        permit_index = int(selection) - 1
        if not 0 <= permit_index < len(SR_Collins_Parking_Permits):
            print("That permit entry number does not exist.")
            return
        permit_to_remove = SR_Collins_Parking_Permits[permit_index]
        if permit_to_remove is None:
            print("That permit entry is already empty.")
            return
        SR_Collins_Parking_Permits[permit_index] = None
        is_permit_recorded = True
    elif selection in SR_Collins_Parking_Permits:
        permit_to_remove = selection
        for index, permit in enumerate(SR_Collins_Parking_Permits):
            if permit == permit_to_remove:
                SR_Collins_Parking_Permits[index] = None
        is_permit_recorded = True
    elif selection in parking_lot_permits:
        permit_to_remove = selection
    else:
        print("That parking permit was not found.")
        return

    if permit_to_remove not in SR_Collins_Parking_Permits:
        for index, permit in enumerate(parking_lot_permits):
            if permit == permit_to_remove:
                parking_lot[index] = 0
                parking_lot_permits[index] = None
    rebuild_open_space_prefix_counts()
    save_parking_data()
    if is_permit_recorded:
        print(f"Removed permit entry: {permit_to_remove}.")
    else:
        print("Parking entry removed from the lot.")


def remove_from_lot():
    selection = input(
        "Enter the person's name or parking spot number to remove: "
    ).strip()
    if selection.isdigit():
        parked_spot = int(selection) - 1
        if not 0 <= parked_spot < PARKING_SPOT_COUNT:
            print("That parking spot number does not exist.")
            return
        if parking_lot[parked_spot] == 0:
            print("That parking spot is already open.")
            return
    else:
        parked_spot = next(
            (
                index
                for index, permit in enumerate(parking_lot_permits)
                if permit == selection
            ),
            None,
        )
    if parked_spot is None:
        print("That person is not currently parked in the lot.")
        return

    parking_lot[parked_spot] = 0
    parking_lot_permits[parked_spot] = None
    rebuild_open_space_prefix_counts()
    save_parking_data()
    print(f"Removed from parking spot {parked_spot + 1}.")


def find_earliest_open_space():
    if not open_space_prefix_counts or open_space_prefix_counts[-1] == 0:
        return None

    lower = 0
    upper = len(open_space_prefix_counts) - 1
    while lower < upper:
        middle = (lower + upper) // 2
        if open_space_prefix_counts[middle] > 0:
            upper = middle
        else:
            lower = middle + 1
    return lower


def get_absent_run_counts():
    permit_holders = {
        permit
        for permit in SR_Collins_Parking_Permits
        if permit is not None
    }
    return {
        permit: sum(permit not in run for run in run_history)
        for permit in permit_holders
    }


def count_permits_not_parked_in_recent_runs():
    if len(run_history) < RUN_HISTORY_LIMIT:
        print(
            f"Only {len(run_history)} completed runs are recorded; "
            f"{RUN_HISTORY_LIMIT} are required."
        )
        return

    absent_run_counts = get_absent_run_counts()
    not_parked_permits = sorted(
        permit
        for permit, absent_runs in absent_run_counts.items()
        if absent_runs == RUN_HISTORY_LIMIT
    )
    print(
        f"{len(not_parked_permits)} permit holder(s) did not park during or "
        f"remain parked at the end of any of the last {RUN_HISTORY_LIMIT} runs."
    )
    if not_parked_permits:
        print("Permit holders:")
        for permit in not_parked_permits:
            print(f"- {permit}")


def remove_absent_permit_holders():
    if len(run_history) < RUN_HISTORY_LIMIT:
        print(
            f"Only {len(run_history)} completed runs are recorded; "
            f"{RUN_HISTORY_LIMIT} are required."
        )
        return

    absent_run_counts = get_absent_run_counts()
    permits_to_remove = {
        permit
        for permit, absent_runs in absent_run_counts.items()
        if absent_runs >= 3
    }
    if not permits_to_remove:
        print("No permit holders were absent for at least 3 of the last 30 runs.")
        return

    for index, permit in enumerate(SR_Collins_Parking_Permits):
        if permit in permits_to_remove:
            SR_Collins_Parking_Permits[index] = None
    for index, permit in enumerate(parking_lot_permits):
        if permit in permits_to_remove:
            parking_lot[index] = 0
            parking_lot_permits[index] = None

    rebuild_open_space_prefix_counts()
    save_parking_data()
    print(
        f"Removed {len(permits_to_remove)} permit holder(s) absent in at least "
        "3 of the last 30 runs:"
    )
    for permit in sorted(permits_to_remove):
        print(f"- {permit}")


def record_completed_run():
    permit_holders = {
        permit
        for permit in SR_Collins_Parking_Permits
        if permit is not None
    }
    parked_at_end = {
        permit
        for permit in parking_lot_permits
        if permit is not None and permit in permit_holders
    }
    run_history[-1][:] = sorted(set(run_history[-1]) | parked_at_end)
    save_parking_data()


def park_in_lot():
    parking_lot_permit = input("Enter your permit or identifier to park: ")
    if parking_lot_permit not in set(SR_Collins_Parking_Permits):
        print("No parking permit was found; continuing with parking.")

    current_spot = next(
        (
            index
            for index, permit in enumerate(parking_lot_permits)
            if permit == parking_lot_permit
        ),
        None,
    )
    if current_spot is not None:
        print(f"This entry is already parked in spot {current_spot + 1}.")
        return

    if sum(parking_lot) >= PARKING_SPOT_COUNT:
        print(f"The parking lot is full ({PARKING_SPOT_COUNT} spaces maximum).")
        return

    open_spot = find_earliest_open_space()
    if open_spot is None:
        print("The parking lot is full.")
        return

    parking_lot[open_spot] = 1
    parking_lot_permits[open_spot] = parking_lot_permit
    rebuild_open_space_prefix_counts()
    if (
        parking_lot_permit in SR_Collins_Parking_Permits
        and parking_lot_permit not in run_history[-1]
    ):
        run_history[-1].append(parking_lot_permit)
    save_parking_data()
    print(f"You are parked in spot {open_spot + 1}.")


def permit_sort_key(permit):
    if any(character.isdigit() for character in permit):
        category = 2
    elif permit and permit[0].islower():
        category = 1
    else:
        category = 0
    return category, permit.casefold(), permit


def binary_sort_permits():
    sorted_permits = []
    for permit in (
        entry for entry in SR_Collins_Parking_Permits if entry is not None
    ):
        lower = 0
        upper = len(sorted_permits)
        while lower < upper:
            middle = (lower + upper) // 2
            if permit_sort_key(sorted_permits[middle]) <= permit_sort_key(permit):
                lower = middle + 1
            else:
                upper = middle
        sorted_permits.insert(lower, permit)

    sorted_permits.extend(
        [None] * (len(SR_Collins_Parking_Permits) - len(sorted_permits))
    )
    SR_Collins_Parking_Permits[:] = sorted_permits

    save_parking_data()
    print("Permit array sorted: uppercase, lowercase, then numbered entries.")


def view_parking_lot():
    print("\nParking lot entries:")
    for spot_number, (occupied, permit) in enumerate(
        zip(parking_lot, parking_lot_permits),
        start=1,
    ):
        if occupied:
            print(f"Spot {spot_number}: Occupied - {permit}")
        else:
            print(f"Spot {spot_number}: Open")

    print("\nAuthorized permits:")
    for entry_number, permit in enumerate(SR_Collins_Parking_Permits, start=1):
        entry = permit if permit is not None else "[empty slot]"
        print(f"{entry_number}. {entry}")


while True:
    print("\nParking Permit System")
    print("1. Enter a permit")
    print("2. Remove a permit")
    print("3. Park in Lot")
    print("4. Remove from Lot")
    print("5. Search for earliest open parking spot")
    print("6. View parking lot and permits")
    print("7. Count permit holders not parked in the last 30 runs")
    print("8. Remove absent permit holders")
    print("9. Sort permit array")
    print("10. Quit")
    choice = input("Choose an option (1-10): ").strip()

    if choice == "1":
        enter_permits()
    elif choice == "2":
        remove_permit()
    elif choice == "3":
        park_in_lot()
    elif choice == "4":
        remove_from_lot()
    elif choice == "5":
        open_spot = find_earliest_open_space()
        if open_spot is None:
            print("The parking lot is full.")
        else:
            print(f"The earliest open parking spot is {open_spot + 1}.")
    elif choice == "6":
        view_parking_lot()
    elif choice == "7":
        count_permits_not_parked_in_recent_runs()
    elif choice == "8":
        remove_absent_permit_holders()
    elif choice == "9":
        binary_sort_permits()
    elif choice == "10":
        record_completed_run()
        break
    else:
        print("Invalid option. Choose 1 through 10.")