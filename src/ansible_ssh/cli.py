"""CLI for ansible-ssh."""

import argparse
import json
import os
import subprocess
import sys


def get_host_vars(inventory: str, hostname: str) -> dict:
    """Get host variables from Ansible inventory."""
    cmd = ["ansible-inventory", "-i", inventory, "--host", hostname]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"Error: Failed to get host variables from inventory", file=sys.stderr)
        print(f"stderr: {e.stderr}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: Failed to parse inventory output as JSON", file=sys.stderr)
        print(f"Details: {e}", file=sys.stderr)
        sys.exit(1)


def list_inventory(inventory: str) -> dict:
    """List all hosts from Ansible inventory."""
    cmd = ["ansible-inventory", "-i", inventory, "--list"]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        return json.loads(result.stdout)
    except subprocess.CalledProcessError as e:
        print(f"Error: Failed to list inventory", file=sys.stderr)
        print(f"stderr: {e.stderr}", file=sys.stderr)
        sys.exit(1)
    except json.JSONDecodeError as e:
        print(f"Error: Failed to parse inventory output as JSON", file=sys.stderr)
        print(f"Details: {e}", file=sys.stderr)
        sys.exit(1)


def exec_ssh_with_password(ssh_cmd: list, password: str) -> None:
    """Execute SSH using sshpass with password."""
    try:
        subprocess.run(["sshpass", "-V"], capture_output=True, check=True)
        cmd = ["sshpass", "-p", password] + ssh_cmd
        os.execvp("sshpass", cmd)
    except (subprocess.CalledProcessError, FileNotFoundError):
        print(f"Note: Install sshpass for automatic password authentication.", file=sys.stderr)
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
        "-l", "--list", action="store_true", help="List all hosts from inventory and exit"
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


def build_ssh_command(host_vars: dict, ssh_args: list) -> tuple:
    """Build SSH command from host variables and additional args."""
    host = host_vars.get("ansible_host")
    port = host_vars.get("ansible_port")
    user = host_vars.get("ansible_user")
    password = host_vars.get("ansible_password")

    if not host:
        print("Error: ansible_host not found in inventory", file=sys.stderr)
        sys.exit(1)

    if not user:
        print("Error: ansible_user not found in inventory", file=sys.stderr)
        sys.exit(1)

    # Build SSH command: ssh [options] user@host [command...]
    ssh_cmd = ["ssh"]

    # Add port using -o format if non-default
    if port and str(port) != "22":
        ssh_cmd.extend(["-o", f"Port={port}"])

    # Add destination
    ssh_cmd.append(f"{user}@{host}")

    # Add any additional SSH arguments
    ssh_cmd.extend(ssh_args)

    return ssh_cmd, password


def main() -> None:
    """Main entry point."""
    args = parse_args()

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
