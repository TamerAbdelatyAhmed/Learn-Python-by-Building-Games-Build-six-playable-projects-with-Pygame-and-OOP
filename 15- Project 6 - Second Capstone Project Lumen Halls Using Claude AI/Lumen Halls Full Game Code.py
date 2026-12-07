"""
LUMEN HALLS: FULL SOLUTION AND SECTION WRAP-UP
=================================================
A text-based adventure game (Lectures 47–51) featuring room navigation, 
inventory management, locked exits, environmental hazards, and save/load.
"""

import json


# ──────────────────────────────────────────────────────────────────────
# CLASSES: Core Game Objects
# ──────────────────────────────────────────────────────────────────────

class Room:
    """Represents a location in the game world."""
    def __init__(self, name, description):
        self.name = name                          # Unique identifier for the room
        self.description = description            # Narrative text shown to the player
        self.exits = {}                           # Maps directions (e.g., "north") to destination room names
        self.items = []                           # List of collectibles available in this room
        self.locked_exits = {}                    # Maps directions to required items for access

    def connect(self, direction, room_name, requires_item=None):
        """Link two rooms with a directional exit."""
        self.exits[direction] = room_name
        if requires_item:
            self.locked_exits[direction] = requires_item


class Player:
    """Tracks the player's current location and collected items."""
    def __init__(self, starting_room):
        self.current_room = starting_room         # Name of the room the player is currently in
        self.inventory = []                       # List of items currently held by the player


# ──────────────────────────────────────────────────────────────────────
# WORLD CONFIGURATION & CONSTANTS
# ──────────────────────────────────────────────────────────────────────

HAZARD_ROOMS = {"chasm": "rope"}  # Rooms that require specific items to safely traverse without falling

def build_world():
    """Constructs the game map and populates rooms with exits, items, and connections."""
    entrance = Room("entrance", "A dim stone entrance hall. A corridor leads north.")
    corridor = Room("corridor", "A narrow corridor. A heavy door blocks the way east. A cold "
                             "draft comes from a passage north.")
    chasm = Room("chasm", "A cracked stone bridge spans a dark chasm. It looks unstable.")
    vault = Room("vault", "A quiet vault. Sunlight streams from an opening above — you've made it out.")

    entrance.connect("north", "corridor")
    corridor.connect("south", "entrance")
    corridor.connect("east", "vault", requires_item="brass key")  # Locked exit
    corridor.connect("north", "chasm")
    chasm.connect("south", "corridor")

    corridor.items.append("brass key")
    chasm.items.append("rope")
    return {"entrance": entrance, "corridor": corridor, "chasm": chasm, "vault": vault}


# ──────────────────────────────────────────────────────────────────────
# GAME MECHANICS & HELPERS
# ──────────────────────────────────────────────────────────────────────

def describe_room(room):
    """Prints a room's description and available items/exits."""
    print(f"\n{room.description}")
    if room.items:
        print("You see: " + ", ".join(room.items))
    print("Exits: " + ", ".join(room.exits.keys()))


def move_player(direction, player, current_room):
    """Moves the player to an adjacent room after checking access rules."""
    if direction in current_room.locked_exits:
        needed_item = current_room.locked_exits[direction]
        if needed_item not in player.inventory:
            print(f"That way is locked. You need: {needed_item}.")
            return
    player.current_room = current_room.exits[direction]


def take_item(item_name, player, current_room):
    """Attempts to pick up an item from the current room."""
    item_name = item_name.strip()
    if item_name in current_room.items:
        current_room.items.remove(item_name)
        player.inventory.append(item_name)
        print(f"You take the {item_name}.")
    else:
        print(f"There's no {item_name} here.")


def show_inventory(player):
    """Displays the items currently held by the player."""
    if not player.inventory:
        print("You aren't carrying anything.")
    else:
        print("You are carrying: " + ", ".join(player.inventory))


def check_hazard(player):
    """Checks if the current room is hazardous and the player has the required item. Returns True if game over."""
    room_name = player.current_room
    if room_name in HAZARD_ROOMS:
        needed_item = HAZARD_ROOMS[room_name]
        if needed_item not in player.inventory:
            print(f"\nWithout a {needed_item}, the ground gives way beneath you...")
            print("You fall. Game over.")
            return True
    return False


def save_game(player):
    """Serializes and saves the game state to a JSON file."""
    data = {"current_room": player.current_room, "inventory": player.inventory}
    with open("lumen_save.json", "w") as f:
        json.dump(data, f)
    print("Game saved.")


def load_game(player):
    """Loads a previously saved game state from a JSON file."""
    try:
        with open("lumen_save.json", "r") as f:
            data = json.load(f)
        player.current_room = data["current_room"]
        player.inventory = data["inventory"]
        print("Save file loaded.")
    except FileNotFoundError:
        print("No save file found. Starting fresh.")


# ──────────────────────────────────────────────────────────────────────
# INPUT HANDLING & MAIN LOOP
# ──────────────────────────────────────────────────────────────────────

def handle_command(command, player, world):
    """Parses player input and routes it to the appropriate game function."""
    command = command.strip().lower()
    current_room = world[player.current_room]

    if command in current_room.exits:
        move_player(command, player, current_room)
    elif command == "look":
        describe_room(current_room)
    elif command.startswith("take"):
        item_name = command[5:].strip() if len(command) > 5 else ""
        if item_name:
            take_item(item_name, player, current_room)
        else:
            print("Take what?")
    elif command == "inventory":
        show_inventory(player)
    elif command == "save":
        save_game(player)
    elif command == "load":
        load_game(player)
    else:
        print("I don't understand that command.")


def main():
    """Initializes the game, loads the world, and runs the main interaction loop."""
    world = build_world()
    player = Player("entrance")

    print("=" * 40)
    print("           LUMEN HALLS")
    print("=" * 40)
    describe_room(world[player.current_room])

    while True:
        command = input("\n> ")
        handle_command(command, player, world)

        if check_hazard(player):
            break
        if player.current_room == "vault":
            print("\nYou've reached the vault. You win!")
            break


if __name__ == "__main__":
    main()
