"""CLI for ansible-ssh."""

import argparse
import json
import os
import shlex
import subprocess
import sys


def get_host_vars(inventory: str, hostname: str) -> dict:
    """Get host variables from Ansible inventory."""
    cmd = ["ansible-inventory", "-i", inventory, "--host", hostname]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print("Error: Failed to get host variables from inventory", file=sys.stderr)
        print(f"stderr: {e.stderr}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print("Error: Failed to parse inventory output as JSON", file=sys.stderr)
        print(f"Details: {e}", file=sys.stderr)
        sys.exit(1)


def list_inventory(inventory: str) -> dict:
    """List all hosts from Ansible inventory as JSON."""
    cmd = ["ansible-inventory", "-i", inventory, "--list"]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print("Error: Failed to list inventory", file=sys.stderr)
        print(f"stderr: {e.stderr}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print("Error: Failed to parse inventory output as JSON", file=sys.stderr)
        print(f"Details: {e}", file=sys.stderr)
        sys.exit(1)


def show_graph(inventory: str) -> None:
    """Show inventory graph (tree view) from ansible-inventory."""
    cmd = ["ansible-inventory", "-i", inventory, "--graph"]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(result.stdout, end="")
    except subprocess.CalledProcessError as e:
        print("Error: Failed to show inventory graph", file=sys.stderr)
        print(f"stderr: {e.stderr}", file=sys.stderr)
        sys.exit(1)


def exec_ssh_with_password(ssh_cmd: list, password: str) -> None:
    """Execute SSH using sshpass with password."""
    try:
        subprocess.run(["sshpass", "-V"], capture_output=True, check=True)
        cmd = ["sshpass", "-p", password] + ssh_cmd
        os.execvp("sshpass", cmd)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print("Note: Install sshpass for automatic password authentication.", file=sys.stderr)
        print(f"Password: {password}", file=sys.stderr)
        os.execvp("ssh", ssh_cmd)


def parse_args():
    """Parse arguments using argparse.

    Format: ansible-ssh -i INVENTORY [options] [hostname] [ssh_args...]

    All unknown arguments after hostname are passed to SSH.
    """
    parser = argparse.ArgumentParser(
        prog="ansible-ssh",
        description="SSH wrapper for Ansible dynamic inventory",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""Examples:
  List all hosts:
    ansible-ssh -i run.sh -l

  Show inventory graph:
    ansible-ssh -i run.sh -g

  Connect to a host:
    ansible-ssh -i run.sh HOSTNAME
    ansible-ssh -i run.sh HOSTNAME -v
    ansible-ssh -i run.sh HOSTNAME ls -la
    ansible-ssh -i run.sh HOSTNAME -N -L 8080:localhost:80
""",
    )

    parser.add_argument(
        "-i", "--inventory", required=True, help="Ansible inventory source (e.g., run.sh)"
    )

    parser.add_argument(
        "-l", "--list", action="store_true", help="List all hosts from inventory as JSON and exit"
    )

    parser.add_argument(
        "-g", "--graph", action="store_true", help="Show inventory graph (tree view) and exit"
    )

    parser.add_argument(
        "--no-password", action="store_true", help="Disable automatic password authentication"
    )

    parser.add_argument(
        "--version", action="version", version=f"%(prog)s {__import__('ansible_ssh').__version__}"
    )

    parser.add_argument(
        "hostname", nargs="?", help="Hostname to connect to (as defined in inventory)"
    )

    # Parse known args - unknown args will be in the second return value
    args, unknown_args = parser.parse_known_args()

    # Store unknown args as ssh_args
    args.ssh_args = unknown_args

    return args


def _parse_ssh_args(arg_string: str) -> list:
    """Parse SSH argument string into list, handling quotes."""
    if not arg_string:
        return []
    return shlex.split(arg_string)


def build_ssh_command(host_vars: dict, ssh_args: list) -> tuple:
    """Build SSH command from host variables and additional args.

    Maps Ansible SSH variables to ssh -o options:
    - ansible_ssh_private_key_file / ansible_ssh_key_file -> IdentityFile
    - ansible_ssh_host_key_checking -> StrictHostKeyChecking
    - ansible_ssh_ciphers -> Ciphers
    - ansible_ssh_kex_algorithms -> KexAlgorithms
    - ansible_ssh_timeout -> ConnectTimeout
    - ansible_ssh_extra_args -> Additional SSH arguments
    - ansible_ssh_common_args -> Common SSH arguments
    """
    # Support both ansible_host and ansible_ssh_host aliases
    host = host_vars.get("ansible_host") or host_vars.get("ansible_ssh_host")
    # Support both ansible_port and ansible_ssh_port aliases
    port = host_vars.get("ansible_port") or host_vars.get("ansible_ssh_port")
    # Support both ansible_user and ansible_ssh_user aliases
    user = host_vars.get("ansible_user") or host_vars.get("ansible_ssh_user")
    # Support both ansible_password and ansible_ssh_pass aliases
    password = host_vars.get("ansible_password") or host_vars.get("ansible_ssh_pass")

    if not host:
        print("Error: ansible_host not found in inventory", file=sys.stderr)
        sys.exit(1)

    if not user:
        print("Error: ansible_user not found in inventory", file=sys.stderr)
        sys.exit(1)

    # Build SSH command: ssh [options] user@host [command...]
    ssh_cmd = ["ssh"]

    # Add ssh config options using -o format
    # Port (only if non-default)
    if port and str(port) != "22":
        ssh_cmd.extend(["-o", f"Port={port}"])

    # Identity file (private key)
    key_file = host_vars.get("ansible_ssh_private_key_file") or host_vars.get(
        "ansible_ssh_key_file"
    )
    if key_file:
        ssh_cmd.extend(["-o", f"IdentityFile={key_file}"])

    # Host key checking
    host_key_checking = host_vars.get("ansible_ssh_host_key_checking")
    if host_key_checking is not None:
        value = "no" if host_key_checking in (False, "no", "false", "False", "0") else "yes"
        ssh_cmd.extend(["-o", f"StrictHostKeyChecking={value}"])

    # Ciphers
    ciphers = host_vars.get("ansible_ssh_ciphers")
    if ciphers:
        ssh_cmd.extend(["-o", f"Ciphers={ciphers}"])

    # Kex algorithms
    kex_algorithms = host_vars.get("ansible_ssh_kex_algorithms")
    if kex_algorithms:
        ssh_cmd.extend(["-o", f"KexAlgorithms={kex_algorithms}"])

    # Connection timeout
    timeout = host_vars.get("ansible_ssh_timeout")
    if timeout:
        ssh_cmd.extend(["-o", f"ConnectTimeout={timeout}"])

    # Common args (applied to all SSH connections)
    common_args = host_vars.get("ansible_ssh_common_args")
    if common_args:
        ssh_cmd.extend(_parse_ssh_args(common_args))

    # Extra args (host-specific)
    extra_args = host_vars.get("ansible_ssh_extra_args")
    if extra_args:
        ssh_cmd.extend(_parse_ssh_args(extra_args))

    # Add destination
    ssh_cmd.append(f"{user}@{host}")

    # Add any additional SSH arguments from command line
    ssh_cmd.extend(ssh_args)

    return ssh_cmd, password


def main() -> None:
    """Main entry point."""
    args = parse_args()

    # If -g/--graph, show inventory graph and exit
    if args.graph:
        show_graph(args.inventory)
        sys.exit(0)

    # If -l/--list, print all hosts and exit
    if args.list:
        hosts = list_inventory(args.inventory)
        print(json.dumps(hosts, indent=2))
        sys.exit(0)

    # Hostname is required for SSH mode
    if args.hostname is None:
        print("Error: hostname is required (unless using -l/--list)", file=sys.stderr)
        sys.exit(1)

    # Get host variables from inventory
    host_vars = get_host_vars(args.inventory, args.hostname)

    # Build SSH command
    ssh_cmd, password = build_ssh_command(host_vars, args.ssh_args)

    # Print connection info to stderr
    print(f"Connecting to {args.hostname} ({host_vars.get('ansible_host')})...", file=sys.stderr)

    # Execute SSH
    if not args.no_password and password:
        exec_ssh_with_password(ssh_cmd, password)
    else:
        os.execvp("ssh", ssh_cmd)


if __name__ == "__main__":
    main()
