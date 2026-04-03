# ansible-ssh

SSH wrapper for Ansible dynamic inventory. Zero dependencies (Python stdlib only).

## Features

- **Simple argument parsing**: Uses argparse, unknown arguments pass through to SSH
  - `-l` / `--list`: List all hosts (equivalent to `ansible-inventory --list`)
- **SSH drop-in replacement**: Everything after hostname is passed directly to SSH
- **Automatic authentication**: Uses `sshpass` if available, otherwise displays password
- **SSH config mapping**: Maps Ansible variables to SSH options
  - `ansible_port` → `-o Port=<port>`
  - `ansible_host` → destination host
  - `ansible_user` → destination user

## Usage

```bash
# List all hosts from inventory
ansible-ssh -i run.sh -l

# SSH to a host
ansible-ssh -i run.sh YOUR_HOSTNAME

# SSH options are passed through
ansible-ssh -i run.sh YOUR_HOSTNAME -v
ansible-ssh -i run.sh YOUR_HOSTNAME ls -la
ansible-ssh -i run.sh YOUR_HOSTNAME -N -L 8080:localhost:80
ansible-ssh -i run.sh YOUR_HOSTNAME -o ConnectTimeout=5

# Disable automatic password (key-based only)
ansible-ssh -i run.sh --no-password YOUR_HOSTNAME
```

## Installation

```bash
# Using uv (recommended)
uv pip install -e .

# Or using pip
pip install -e .
```

## Requirements

- Python >= 3.9
- `ansible-inventory` (from Ansible)
- `sshpass` (optional, for automatic password authentication)

## How it Works

1. `-l` / `--list`: Calls `ansible-inventory -i <inventory> --list` to list all hosts
2. SSH mode: Calls `ansible-inventory -i <inventory> --host <hostname>` to get host variables
3. Extracts connection info: `ansible_host`, `ansible_port`, `ansible_user`, `ansible_password`
4. Constructs SSH command:
   ```
   ssh -o Port=<port> <user>@<host> [hostname_args...]
   ```
5. If password exists and `sshpass` is installed, uses it for automatic authentication
6. Falls back to standard SSH (displays password if available)

## Inventory Format

Expects inventory to return JSON with these fields:

```json
{
    "ansible_host": "1.1.1.1",
    "ansible_port": "22",
    "ansible_user": "user",
    "ansible_password": "secretpassword"
}
```

## Tips

- Install `sshpass` for seamless password authentication: `apt install sshpass`
- Use `--no-password` if you only want key-based authentication
- All SSH options work after hostname: `-v`, `-N`, `-L`, `-R`, `-D`, `-o`, etc.
