# Linux, Ubuntu & virtual machines (Multipass)

!!! abstract "Definition"
    - **Linux** is an operating system **kernel**: the core that manages CPU, memory, disks and processes.
    - **Ubuntu** is a **distribution**: Linux plus tools, a package manager and settings.
    - A **virtual machine** (VM) is a **complete computer simulated in software**, with its own operating system.
    - **Multipass** is a tool that creates Ubuntu VMs with one command.

??? quote "Official wording"
    **Linux.** "Linux is a clone of the operating system Unix, written from scratch by Linus Torvalds with
    assistance from a loosely-knit team of hackers across the Net." ([kernel.org: What is Linux?](https://www.kernel.org/linux.html))

??? quote "Official wording"
    **Multipass.** "Multipass is a tool to generate cloud-style virtual machines quickly on Linux, macOS
    and Windows." ([Multipass documentation](https://documentation.ubuntu.com/multipass/en/latest/))

## Why engineers need Linux
- Almost every server you deploy to runs Linux: [EC2](../cloud/ec2.md) instances, Docker containers, Kubernetes nodes and CI runners.
- At a client site you **debug other people's machines**. You need to see which processes are running, which port is taken,
  why a file can't be read, and where the logs are. Without the shell you can't debug.
- AI can write commands for you, but you still have to **read and verify** them before running them on production.

!!! tip "In plain words"
    The kernel is the engine and the distribution is the whole car: the same engine with different seats and dashboards. The shell is the steering wheel, and the terminal is the driver's seat you sit in.

## Kernel, distribution, shell

| Layer | What it is | Examples |
|-------|-----------|----------|
| **Kernel** | the core that manages CPU, memory, devices, processes | Linux |
| **Distribution** | kernel + tools + package manager + defaults | Ubuntu, Debian, Fedora, Amazon Linux |
| **Shell** | the program that reads your commands | `bash`, `zsh`, `sh` |
| **Terminal** | the window the shell runs in | Windows Terminal, macOS Terminal, VS Code |

**Ubuntu LTS** (Long-Term Support): "LTS are released every two years and receive 5 years of standard security
maintenance." ([Ubuntu release cycle](https://ubuntu.com/about/release-cycle)). Prefer LTS releases (22.04, 24.04, 26.04) for servers.

```mermaid
flowchart TB
  U[You] --> T["Terminal: the window"]
  T --> S["Shell: bash<br/>understands 'ls -l'"]
  S --> P["Program: /usr/bin/ls"]
  P -- "system calls: open, read, write" --> K["Kernel: Linux<br/>decides who may do what"]
  K --> H["Hardware: CPU, memory, disk, network"]
```

Programs never touch the hardware themselves. They ask the kernel through **system calls**, and the kernel checks [permissions](permissions.md) each time. To watch it happen, run `strace -c ls` on a Linux machine.

## Virtual machines
A **VM** is a complete computer emulated in software: its own kernel, disk and network, running on your **host** OS through a
**hypervisor** (Hyper-V on Windows, the Apple Virtualization framework on macOS, QEMU/KVM on Linux). With a VM you get a
real Ubuntu server on your laptop, the same kind of machine you will later rent in the cloud, and you can't damage your main OS.

| Term | Definition |
|------|------------|
| **Host** | the real computer |
| **Guest** | the operating system inside the VM |
| **Hypervisor** | the software that runs VMs. **Type 1** runs directly on the hardware (VMware ESXi, Xen, AWS Nitro); **type 2** runs inside a normal OS (VirtualBox) |
| **Image** | the template that a VM or container starts from |
| **Snapshot** | a saved state you can return to |

### VM or container?

```mermaid
flowchart TB
  subgraph V["Virtual machines"]
    direction TB
    HW1[Hardware] --> HY[Host OS + hypervisor]
    HY --> G1["VM 1<br/>own kernel + app"]
    HY --> G2["VM 2<br/>own kernel + app"]
  end
  subgraph C["Containers"]
    direction TB
    HW2[Hardware] --> OS["Linux: one shared kernel"]
    OS --> C1["Container 1<br/>app + its libraries"]
    OS --> C2["Container 2<br/>app + its libraries"]
  end
```

| | Virtual machine | Container (Docker) |
|-|-----------------|--------------------|
| Contains | a whole operating system | your app and its libraries |
| Starts in | tens of seconds | about a second |
| Size | gigabytes | often tens to hundreds of MB |
| Isolation | stronger: separate kernel | weaker: shared kernel |
| Use it to | learn Linux, run a full server | package and ship one app |

Cloud servers are VMs, and containers usually run *inside* them. So you need both ideas.

## Multipass essentials

```bash
multipass find                         # images you can launch (Ubuntu releases, …)
multipass launch 24.04 --name demo-linux --cpus 2 --memory 2G --disk 10G
multipass list                         # name, state, IPv4, image
multipass info demo-linux
multipass shell demo-linux               # open a shell INSIDE the VM (user: ubuntu)
multipass exec demo-linux -- uname -a    # run one command without entering
multipass stop demo-linux && multipass start demo-linux
multipass delete demo-linux && multipass purge        # remove permanently
```

### Sharing files between host and VM
> There are two ways: "the `mount` command, that maps a local folder to a new or existing folder in the instance's
> filesystem" and "the `transfer` command, that copies files to and from an instance."
> ([Multipass: share data with an instance](https://documentation.ubuntu.com/multipass/en/latest/how-to-guides/manage-instances/share-data-with-an-instance/))

```bash
multipass mount ./share demo-linux:/home/ubuntu/share      # live two-way folder
multipass umount demo-linux
multipass transfer key.pem demo-linux:/home/ubuntu/        # one-off copy
```
A **mount** attaches a storage location into the directory tree so that it appears as a normal folder. Edit code in VS Code on
the host and run it inside the VM.

Windows tip: if `multipass` can't connect to its daemon, restart the Multipass service, or switch the driver to Hyper-V
(`multipass set local.driver=hyperv`) on editions that support it.

## Installing software with `apt`

Ubuntu installs software from signed online repositories instead of downloaded installers:

```bash
sudo apt update                  # refresh the LIST of available versions (installs nothing)
sudo apt upgrade                 # install newer versions of what you have
sudo apt install -y nginx jq     # install packages and everything they need
apt search postgres              # find a package
apt show nginx                   # what is it, which version?
sudo apt remove nginx            # remove, keep its settings
sudo apt purge nginx             # remove settings too
```

| Distribution | Package tool | Install command |
|--------------|--------------|-----------------|
| Ubuntu, Debian | `apt` (`.deb`) | `sudo apt install nginx` |
| Fedora, RHEL, Amazon Linux 2023 | `dnf` (`.rpm`) | `sudo dnf install nginx` |
| Alpine (common in containers) | `apk` | `apk add nginx` |
| Arch | `pacman` | `sudo pacman -S nginx` |
| SUSE | `zypper` | `sudo zypper install nginx` |

`Unable to locate package` nearly always means you skipped `apt update` on a new machine.

## Your first ten minutes on an unknown server

These only look; they change nothing:

```bash
hostname; whoami                 # where am I, and as whom?
cat /etc/os-release              # which distribution and version?
uptime                           # how long running, how busy? (load average)
nproc; free -h; df -h            # processors, memory, disk space
systemctl --failed               # has any service failed?
sudo ss -tlpn                    # what is listening, on which ports?
last -n 5                        # who logged in recently?
```

**Reading load average:** `load average: 3.90, 2.10, 1.05` covers the last 1, 5 and 15 minutes. Compare it with `nproc`. A load of 4 is full on 4 processors and relaxed on 16. Here the numbers are rising, so whatever is happening started recently.

## Where Linux shows up next
[Filesystem](filesystem.md) → [users & groups](users-groups.md) → [permissions](permissions.md) → [processes](processes.md) →
[signals & background jobs](jobs-signals.md) → [logs](redirection-logs.md) → [scripts](shell-scripting.md) →
[environment variables](environment-variables.md) → then the same skills on [EC2](../cloud/ec2.md).

## Check yourself

??? question "Is Ubuntu an operating system or a kernel?"
    A distribution: the Linux kernel plus tools, a package manager and settings. Debian and Fedora use the same kernel project with different surroundings.

??? question "Why practise in a VM and not on your Mac's own terminal?"
    macOS is a different Unix. It has no `apt`, `systemctl` or `ss`, and some commands take different options. A VM matches the servers you'll use, and you can delete it if it breaks.

## Related
[Filesystem & navigation](filesystem.md) · [Cloud computing](../cloud/cloud-computing.md) · [EC2](../cloud/ec2.md) · [SSH](../tools/ssh.md)

## Sources
- [kernel.org: What is Linux?](https://www.kernel.org/linux.html)
- [Ubuntu release cycle](https://ubuntu.com/about/release-cycle)
- [Multipass documentation](https://documentation.ubuntu.com/multipass/en/latest/) · [Share data with an instance](https://documentation.ubuntu.com/multipass/en/latest/how-to-guides/manage-instances/share-data-with-an-instance/)
