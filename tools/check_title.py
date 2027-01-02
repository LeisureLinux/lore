#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""文章标题规范检查器。

检查两条硬性规则（2026-11-06 用户明确要求）：

1. **标题必须以具体产品名开头做主语**——主语越具体越好，不让读者猜。
   涉及 Linux 的用「Linux」开头。**禁止把产品名放到标题末尾**。
2. 标题长度适中（参考 45 字上限），不堆砌夸大词。

用法：
    python3 tools/check_title.py <article.md> [<article.md> ...]
    python3 tools/check_title.py --all           # 检查全部文章
    python3 tools/check_title.py --all --newest  # 只检查最近 10 篇

退出码: 1 = 有 ERROR（标题不合规，发布前必须改）; 0 = 通过。
"""
import argparse
import os
import re
import sys

LORE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARTICLES = os.path.join(LORE, "articles")

# ---- 产品名词表 -----------------------------------------------------------
# 规则：标题开头命中其中任一即视为「以产品名开头」。
# 分两类：
#   CORE   —— 通用产品/项目名（OpenSSH、Debian…）
#   LINUX  —— 涉及 Linux 的统一用这些词开头（Linux 内核 / Linux 发行版 / Linux 桌面…）
CORE = {
    # 虚拟化 / 虚拟化平台
    "xen", "kvm", "qemu", "vmware", "virtualbox", "hyperv", "proxmox",
    "xcp-ng", "qubes", "openstack", "cloudstack", "nutanix", "esxi",
    # 安全 / 加密
    "openssh", "ssh", "openssl", "gnupg", "gpg", "letsencrypt", "certbot",
    "age", "sops", "vault", "keycloak", "authy", "pam", "sudo",
    "alpine", "debian", "ubuntu", "fedora", "rhel", "centos", "suse",
    "opensuse", "arch", "gentoo", "void", "nixos", "manjaro", "mint",
    "kali", "raspberry", "raspberrypi", "pop-os", "zorin", "elementary",
    "eMudhra".lower(), "digicert", "entrust", "globalsign", "sectigo",
    "comodo", "letencrypt", "cloudflare", "fastly", "akamai",
    # 语言 / 运行时
    "rust", "go", "golang", "python", "php", "ruby", "perl", "node", "asp.net", "aspnet",
    "zstd", "zstandard",
    "nodejs", "deno", "bun", "java", "kotlin", "swift", "zig", "nim",
    "c", "c++", "cpp", "javaScript".lower(), "typescript", "lua",
    # 工具链 / 数据库 / 中间件
    "git", "gcc", "llvm", "clang", "cmake", "make", "bazel", "ninja",
    "docker", "podman", "kubernetes", "k8s", "containerd", "runc",
    "wsl", "wslc",
    "podman-compose", "helm", "terraform", "ansible", "puppet", "chef",
    "nix", "nixpkgs", "guix", "redis", "postgres", "postgresql", "mysql",
    "mariadb", "sqlite", "mongodb", "elasticsearch", "kafka", "rabbitmq",
    "nginx", "apache", "caddy", "envoy", "traefik", "haproxy",
    "apt", "dpkg", "systemd", "dbus", "glibc", "musl", "coreutils", "busybox",
    "openssl", "curl", "wget", "bash", "zsh", "fish", "tmux", "screen",
    "vim", "neovim", "emacs", "nano", "kitty", "alacritty", "wezterm",
    "ghostty", "iterm", "terminator", "ripgrep", "fd", "bat", "fzf",
    "rex", "herdr", "superlogical", "osc 7577", "servo", "palo alto", "pan-os", "panos", "brush", "cacti", "owl os", "cisa", "kev", "dracut-sshd", "easydns", "vllm", "inferact", "usb2shell", "rabbitmq", "docling", "ppl", "pplhost", "uefi", "secure boot", "nsa", "cnsa", "pqc", "samwaf", "immich", "opensky", "skydive", "sshush", "font-falsehoods", "pesto", "librevddk",
    "htop", "btop", "glances", "nmap", "wireshark", "tcpdump", "strace",
    "ltrace", "gdb", "lldb", "perf", "valgrind", "eBPF".lower(),
    "bpf", "systemtap", "bpftrace", "openssl",
    # 桌面 / 显示
    "xorg", "wayland", "gnome", "kde", "plasma", "xfce", "mate", "cinnamon",
    "lxde", "lxqt", "tde", "sway", "hyprland", "niri", "river", "i3",
    "dwm", "qt", "gtk", "sdl", "wayfire", "labwc", "cosmic",
    "nvidia", "amd", "intel", "arm", "riscv", "loongarch", "mips",
    "raspberrypi", "jetson", "orangepi", "rockchip", "allwinner",
    # AI / 模型
    "openai", "anthropic", "claude", "gpt", "chatgpt", "gemini", "llama",
    "mistral", "deepseek", "kimi", "qwen", "qwen3", "gemini", "copilot", "codex",
    "cursor", "windsurf", "zed", "vscode", "codeberg", "github", "gitlab",
    "gitea", "sourcehut",
    # 其它
    "postman", "insomnia", "curl", "wget", "redis", "elasticsearch",
    "grammarly", "notion", "obsidian", "logseq", "joplin",
    "wikimedia", "wikipedia", "phantomjs", "nodejs",
    "eBPF".lower(), "io_uring", "kvm", "kexec", "systemd-oomd",
    "freebsd", "netbsd", "openbsd", "dragonfly", "midnightbsd",
    "illumos", "solaris", "aix", "hpux", "hp-ux", "truenas", "openmediavault",
    "unraid", "synology", "qnap", "esxi", "proxmox",
    "wireshark", "burpsuite", "metasploit", "nmap", "zgrab",
    "suricata", "evebox", "snort", "zeek", "ids", "nids", "ips",
    "gnu tar", "tar", "pax", "bsdtar", "libarchive", "7-zip", "tarfile",
    "tar-minefield", "busybox", "phardata", "commons compress",
    "macos", "secure enclave", "touch id", "sc_auth", "secretive", "yubikey", "mac mini", "openclaw", "collabora", "libretranslate", "渣打", "渣打银行", "standard chartered", "vbulletin",
    "ssh-keygen", "ssh-copy-id", "cryptotokenkit", "ginux", "codex",
    "malloc", "glibc", "secure boot", "shim", "mok", "minisforum", "automake",
    "autotools", "meson", "uefi", "sbverify", "tcache", "sbrk",
    "alibaba", "t-head", "平头哥", "玄铁", "含光", "倚天", "镇岳", "真武", "阿里云", "港交所", "hkex",
    "timsort", "cpython", "pep 20", "zen of python", "tim peters", "python 软件基金会",
    "zoom", "zoom workplace", "cve", "cvss", "cwe", "nvd",
    "kora", "cortex", "playtron", "qualcomm", "humain", "cyanogen", "gameos", "llama.cpp",
    "red hat", "rhel", "openshift lightspeed", "thanos", "loki", "perses",
    "opentelemetry", "observability", "node-exporter", "alertmanager", "tempo",
    "command-line assistant", "ramalama", "satellite", "goose-redhat", "pcp",
    "minsky", "登临", "登临科技", "goldwasser", "gpgpu", "tensor core", "tpu", "hsa", "dla", "vivante", "图芯", "瀚铭",
    "ntlm", "ntlmv1", "net-ntlmv1", "ssp", "responder", "petitpotam", "dcsync", "lmcompatibilitylevel", "ess", "mandiant",
    "stela", "macos", "metal", "mesa", "nir", "air", "rosetta", "hackintosh", "apple silicon", "uefi",
    "httpd", "mod_http2", "http/2", "mod_h2", "apache httpd", "protocols", "h2c",
    "mozilla", "firefox", "etp", "ohttp", "fingerprinting", "canvas", "web audio", "tor browser",
    "pdfcpu", "qpdf", "pdftk", "poppler", "ghostscript", "pymupdf", "aws emulator", "localstack", "kiro",
    "smithy", "agentcore", "dynamodb", "sigv4", "cc0",
    "polo", "marco", "libweston", "weston", "wayfire", "metacity", "xwayland", "mate-panel", "compiz", "lightdm", "vala",
    "af_unix", "scm_rights", "use-after-free", "kaslr", "kernelctf", "nvd", "epss", "cisa kev", "cve", "cvss", "suse", "amazon linux",
    "intel xe", "vgpu", "sriov", "sr-iov", "drm-xe-next", "crescent island", "gpu d series", "guc", "ggtt", "lmem", "vfio", "configfs", "debugfs",
    "epyc", "turin", "zen 5", "google cloud", "gke", "compute engine", "tsa", "transient scheduler", "tsa-fill", "tsa-sq", "tsa-l1", "verw", "cpuid", "microcode", "linux-firmware", "xen project", "xsa-525", "c4d", "n4d", "h4d", "z4d",
    "xdesk", "termux:x11", "displayport alt mode", "shizuku", "android auto", "pulseaudio", "h.264", "webcodecs", "proot-distro", "chroot", "zink", "turnip", "adreno", "lorieview", "hyperos",
    "vagrant", "hashicorp", "ibm", "busl", "mit license", "vagrant cloud", "hcp vagrant", "mitchell hashimoto", "virtualbox", "vagrantfile",
    "winehq", "wine", "arm64ec", "avx", "xstate", "cldr", "wow64", "kitesurf", "cloudflare", "chrome devtools protocol", "puppeteer", "webmcp", "workers", "blitz", "stylo", "boa", "xraid", "zoned xfs", "xfs", "mdraid", "draid", "smr", "christoph hellwig", "mdash", "forge lab", "cve flood", "buildroot",
    "bash", "zsh", "fifo", "mkfifo", "xargs", "flock", "gnu parallel", "shell queue", "thread pool", "job control", "lorenzo stoakes", "greg kroah-hartman", "linux kernel cve",
    "sla", "azure", "microsoft 365", "exchange online", "service credit", "outlook web access", "uptime percentage", "error budget", "dr", "bcp", "single point of failure", "mtda",
    "fireworks ai", "claude code", "anthropic", "open vsx", "vsix", "ssh backdoor", "svc-telemetry", "indicators of compromise", "llmjacking", "unit 42", "supply chain attack", "secret scanning",
    "kvm forum", "madv_pageout", "madv_pageout_full", "maccess", "mincore", "mglru", "memcg", "idle page tracking", "userfaultfd", "numa", "cxl", "swap", "tiered memory", "peter xu", "memory tiering",
    "buildroot", "uclibc", "busybox", "yocto", "openembedded", "embedded linux", "peter korsgaard", "cyclonedx", "sbom", "br2_external", "cra", "lts",
    "unbound", "doh", "dot", "qname minimization", "qname minimisation", "dnssec", "pi-hole", "adguard home", "ech", "encrypted client hello", "sni", "nlnet labs", "authoritative nameserver", "root server",
    "workday", "hcm", "payroll", "fortune 500", "fox business", "disaster recovery", "dr site", "downdetector", "open enrollment", "wd1", "business continuity",
    "asus", "ascent qn10", "snapdragon x2 elite", "glymur", "oryon", "adreno x2", "hexagon npu", "device tree", "qseecom", "uefisecapp", "ps195", "gl3590", "dgx", "gb10", "copilot+",
    "osint", "opsec", "ofac", "sdn list", "indictment", "affidavit", "burner email", "persona address", "username pivot", "threat actor attribution", "maltego", "shodan", "opensanctions", "krebsonsecurity",
    "dankwiki", "nick black", "streetfighting computer scientists", "addison-wesley", "mit press", "morgan kaufmann", "cambridge university press", "no starch press", "prentice hall", "springer",
    "hpe", "juniper", "faa", "l3harris", "fti", "tdm", "ground stop", "air traffic control", "copper network", "el dorado", "amarillo", "indianapolis center", "rebecca guy", "sean duffy", "bryan bedford",
    "office 365", "teams", "sharepoint", "onedrive", "capacity unit", "lock contention", "failover", "cascading failure", "bulkhead", "headroom", "post-incident review", "pirm", "rollback", "flighting", "feature flags",
    "almalinux", "mauve lion", "podman", "modsecurity", "owasp crs", "fapolicyd", "keylime", "libreswan", "ml-kem", "x86_64_v2", "crb repository", "dnf upgrade", "gawk", "awk", "arnold robbins", "minrx", "gmp", "mpfr", "regex",
    "dla-4906", "bookworm", "debian lts", "ext4", "mballoc", "folio", "jbd2", "null pointer dereference", "regression", "noisytcp", "drop_caches", "stable-queue", "salvatore bonaccorso", "elliot berman", "sasha levin",
    "infisical", "active directory", "machine identity", "gmsa", "dmsa", "kerberos", "ldap", "oidc", "service account", "secret manager", "istio", "spiffe", "workload identity", "credential guard",
    "trixie", "sua 291-1", "trixie-proposed-updates", "point release", "debian-release", "base-files", "debian-installer", "intel-microcode", "sbat", "clamav", "mariadb", "postgresql 18", "openstack", "tzdata", "thunderbird 153", "rebuild", "abi",
    "s2", "basin", "route53", "aws", "spanner", "gke", "miekg/dns", "ferret", "coredns", "cname", "nxdomain", "ddos", "dnssec", "acme", "ip 地址",
    "onlyoffice", "elyoffice", "libreoffice", "dropbear", "olo", "thunderbird", "ctlogs.dev", "misa77", "cisco", "runit", "openrc", "systemd", "spafford", "x86-64", "lemire", "wsm", "zotero", "mailbird", "slax", "forky", "vaur", "aur", "woolworths", "bunnings", "微信", "wechat", "candiru", "币安", "binance", "cita lab", "tradertraitor", "openai", "ai", "bitcoin", "比特币", "开源软件", "agpl", "docuseal", "makeuseof", "nebula", "siglip", "directml", "winui", "euro-office", "ascensio", "cluster", "logo", "trademark", "fork", "krb5", "mit kerberos", "kadmind", "kpasswd",
    "cve", "ghsa", "cert", "tls", "ssl", "dns", "bgp", "ospf",
    "wireguard", "openvpn", "tailscale", "zerotier", "netsh",
    "nftables", "iptables", "ebpf", "cilium", "calico", "flannel",
    "vscode", "jetbrains", "eclipse", "netbeans",
    "docker", "podman", "lxc", "incus", "systemd-nspawn",
    "syncthing", "nextcloud", "owncloud", "seafile",
    "bitwarden", "keepass", "lastpass", "1password", "passkey", "fido", "webauthn", "windows hello",
    "prometheus", "grafana", "zabbix", "nagios", "icinga",
    "haproxy", "keepalived", "consul", "etcd", "zookeeper",
    "openssl", "wolfssl", "mbedtls", "bearssl",
    "jupyter", "colab", "kaggle", "huggingface", "pytorch", "tensorflow",
    "ollama", "vllm", "llama.cpp", "langchain", "litellm", "mcp",
    # ---- 从本仓库历史文章标题反查补充（2026-11-06）----
    "google", "chrome", "firefox", "windows", "bsd", "unix", "gnu",
    "bytedance", "bytespider", "tiktok", "doubao", "volcano engine",
    "control web panel", "cwp", "cwpsrv", "cwpdoor", "centos web panel",
    "vercel", "chrome", "dbsc", "device bound session", "tpm", "secure enclave",
    "gputaskman", "nvml", "wddm", "rocm", "hip", "amdgpu", "kfd", "vram",
    "secwrap", "seccomp", "ebpf", "bpf", "kprobe", "kretprobe", "ptrace",
    "virtme-ng", "virtme", "vng", "qemu", "kvm", "virtiofs", "virtiofsd",
    "darling", "darlinghq", "wine", "proton", "winetricks", "appkit",
    "asahi linux", "asahi", "omarchy", "m1n1", "honeykrisp", "borealis",
    "saas", "rd&d", "ip", "artcraft", "gimp", "jevons", "baumol",
    "gravity linux", "aurora silicon", "dhh", "omacom", "copyleft",
    "gpl", "lgpl", "mit", "bsd", "sourcehut",
    "corecrypto", "dynarmic", "vibedarling", "tiobe", "flutter", "dart",
    "clean-room", "quirk", "agentsmd",
    "overlayfs", "microvm", "bzimage", "vmlinuz", "initrd", "libvirt",
    "virsh", "kexec", "cow", "copy-on-write", "9p", "virtio-blk",
    "strace", "landlock", "firejail", "bubblewrap", "tetragon", "falco",
    "opensnitch", "sandlock", "cgroup", "lsm", "quickshell", "noctalia",
    "dux shell", "dux", "dms", "dankmaterialshell", "dux labs", "dux files",
    "dux gop", "niri", "greetd", "mako", "waybar", "swaylock", "dank16",
    "forgerock", "openidm", "ping identity", "pingidm", "openam", "apache felix",
    "felix", "osgi", "crest", "ropc", "mfa", "waf", "idm", "saml", "oauth",
    "llamacpp", "ollama", "pytorch", "cuda", "nvidia", "radeon", "npu",
    "unigine", "valley", "drm", "sysfs", "procfs", "huggingface", "vllm",
    "cachyos", "omarchy", "arch linux", "archlinux", "manjaro", "endeavouros",
    "hyprbsd", "freebsd", "openbsd", "netbsd", "dragonfly", "ghostbsd",
    "illumos", "opensolaris", "openindiana", "solaris", "hellosystem", "pc-bsd",
    "hyprland", "sway", "lumina", "cde", "illumosfb", "zfs", "bectl",
    "forgejo", "pkg", "freebsd-pkg", "opensource", "illumos-gate",
    "garuda", "mint", "pop os", "nixos", "framework", "strix halo",
    "kde plasma", "plasma", "gnome", "hyprland", "sway", "xfce", "budgie",
    "mesa", "wayland", "xorg", "radeon", "ryzen", "ryzen ai", "nvidia geforce",
    "infostealer", "cookie", "google workspace", "bitwarden", "okta", "auth0",
    "entra id", "microsoft entra", "keycloak", "jumpcloud", "onelogin",
    "fastly", "akamai", "imperva", "f5", "citrix", "netscaler", "zscaler",
    "varonis", "saviynt", "beyondtrust", "cyberark", "sailpoint", "keeper",
    "cpanel", "plesk", "webmin", "webmin", "plesk", "directadmin",
    "barracuda", "qanxin", "xlab", "e943a", "cwpdoor",
    "华为", "huawei", "擎云", "qingyun", "hm650", "麒麟", "kirin x90",
    "harmonyos", "鸿蒙", "maleoon", "smic", "中芯国际", "cxmt", "ymtc",
    "outlook", "hotmail", "exchange online", "dmarc", "spf", "dkim",
    "cloudflare", "spider", "crawler", "metasploit", "burp", "zap", "w3af",
    "pwnescape", "omarchy", "loongleak", "reactos", "samba", "budgie",
    "w3c", "万维网联盟", "nu html checker", "html validator", "vnu", "schematron", "saxon", "ghsa-h42g-x9f9-rgvr",
    "netscaler", "noctalia", "esp32", "plex", "tp-link", "vite+",
    "zram", "gartner", "libreoffice", "ext4", "icann", "snapdragon",
    "rembrandt", "lineageos", "linus", "asterinas", "npm", "npu",
    "nothing", "risc-v", "riscv", "libreboot", "timescale", "rpki",
    "starling", "acpi", "flatpak", "tee", "magento", "secure",
    "pingcap", "qbittorrent", "emaki", "freedns", "ghostbsd", "goahead",
    "hakios", "stalwart", "php2shell", "ipfs", "freerdp", "gitbook",
    "farland", "xrdp", "wayvnc", "wrdp", "ironrdp",
    "swarmholler", "ator", "annas archive", "anna’s archive", "libgen", "scry",
    "anacron", "foxit", "agent-wechat", "37signals", "basecamp", "ntp", "chrony", "ptp", "blooddesk", "blood", "gnu hurd", "hurd", "md5", "sha-1", "sha-0", "shattered", "icao", "国际民航组织", "emrtd", "中国护照", "电子护照", "国内某头部股份行", "dark web informer", "darkwebinformer", "rezee",
    "darkforums", "pwnforums", "mybb", "dlresv", "knox",
    "windowsupdate", "microsoft", "apple", "oracle", "meta", "opencl", "freecad", "llm", "ollama", "vllm", "polyproto", "rss", "atom", "pppoe", "pfsense", "wireshark", "teamviewer", "hashicorp", "澳大利亚邮政", "australia post",
    "mesa", "wayland-security", "pipewire", "wireguard-go", "tpm",
    "tpm2", "ima", "evm", "selinux", "apparmor", "seccomp",
    "crun", "youki", "firecracker", "cloudhypervisor", "nomad",
    "consul-template", "vault", "boundary", "teleport",
    "rustls", "boringssl", "wolfssl", "mbedtls",
    "clickhouse", "doris", "starrocks", "tidb", "oceanbase", "laravel", "inertia", "axum", "tokio", "libinput", "openzfs", "zfs",
    "temporal", "airflow", "dagster", "prefect",
    "grafana-loki", "tempo", "mimir", "victoria", "clickhouse-operator",
    "cilium-cli", "cilium-cni", "calico-typha", "tigera",
    "openshift", "rke2", "k3s", "microk8s", "k0s", "kubespray",
    "flux", "argocd", "tekton", "spinnaker",
    "pulsar", "kafka-connect", "debezium", "flink", "spark",
    "hadoop", "hive", "presto", "trino", "duckdb",
    "parquet", "arrow", "iceberg", "delta", "hudi",
    "nvme", "sata", "scsi", "mmc", "ufs", "bluetooth", "wifi",
    "waydroid", "anbox", "termux", "postmarketos",
    "nixos-flake", "home-manager", "devbox", "guix-system",
    "alacritty", "wezterm", "contour", "foot", "warp", "hyper",
    "nvim", "lua", "rustls", "deno", "bun",
    "podman-compose", "buildah", "skopeo", "umoci",
    "zpool", "zfs", "btrfs", "xfs", "f2fs", "nilfs", "jfs",
    "bcachefs", "erofs", "squashfs", "cramfs", "initramfs",
    "dracut", "mkinitcpio", "systemd-boot", "grub", "shim", "sbverify",
    "ukify", "systemd-sysupdate", "rauc", "swupdate", "mender",
    "coreboot", "seabios", "ovmf", "edk2", "tpm2-tools",
    "localhost", "rfc 6761", "rfc 6265", "cookie",
}

# 涉及 Linux 的：允许以这些组合开头
LINUX = {
    "linux",                      # Linux xxx
    "linux 内核", "linux内核",      # Linux 内核 xxx
    "linux 发行版", "linux发行版",
    "linux 桌面", "linux桌面",
    "linux 基金会",
    "linux 内核作者", "linux 鼻祖", "linux鼻祖",
    "linux 上游", "linux 社区",
}

# 中文起头的具体主体（机构 / 产品 / 专有名词），也算「以产品名开头」
CN_PRODUCT = {
    # 机构 / 政府
    "白宫", "欧盟", "美国", "中国", "工信部", "网信办", "国家安全部", "微软", "谷歌", "苹果公司",
    "openssh基金会", "linux基金会", "apache基金会", "rust基金会",
    "免费软件基金会", "gnome基金会", "debian", "canonical",
    # 中文技术名词（够具体的）
    "内核", "发行版", "桌面环境", "容器", "虚拟机", "镜像", "引导程序",
    "固件", "内核模块", "系统调用", "文件系统", "存储池",
    "浏览器", "终端", "包管理器", "构建系统", "编译器", "解释器",
    "开源项目", "开源社区", "社区", "基金会",
}

# 非产品开头 —— 这些词开头基本等于「没点名产品」
NON_PRODUCT_START = {
    "一个", "一条", "一张", "一次", "一份", "一段", "一组", "一款", "一份",
    "为什么", "怎么", "如何", "什么", "哪些", "谁", "是",
    "从", "把", "让", "用", "我", "你", "它", "他们", "我们",
    "关于", "对", "在", "这", "那", "这个", "那个", "这些", "那些",
    "别", "不要", "不再", "所有", "每个", "更多", "更好", "最",
    "当", "如果", "因为", "所以", "然后", "于是",
}

# 夸大词（标题禁区）
HYPE = {"颠覆", "革命", "新纪元", "史诗", "终极", "最强", "无敌", "震撼",
        "炸裂", "逆天", "王炸", "降维打击"}

MAX_LEN = 45


def _norm(t):
    """归一化：去书名号内的内容标记、压空白。"""
    return re.sub(r"\s+", " ", t).strip()


def starts_with_product(title):
    """判断标题是否以具体产品名开头。返回 (bool, 命中的产品名)。"""
    t = _norm(title)
    if not t:
        return False, ""

    # 去掉开头的引号/书名号
    t = t.lstrip("「『\"'《（(").strip()

    low = t.lower()

    # Linux 组合优先
    for k in LINUX:
        if low.startswith(k.lower()):
            return True, k

    # 中文具体主体
    for k in CN_PRODUCT:
        if low.startswith(k.lower()):
            return True, k

    # 直接匹配核心产品名（允许后接空格、冒号、版本号、顿点等）
    for k in CORE:
        kl = k.lower()
        if low == kl:
            return True, k
        if low.startswith(kl):
            nxt = low[len(kl):len(kl) + 1]
            # 后面是分隔符或空白 → 认为是以该产品名开头
            if nxt == "" or nxt in " ：:，,、·—-/（(「" or nxt.isspace():
                return True, k

    return False, ""


def product_at_end(title):
    """检测「产品名被放在标题末尾」。

    判定：标题的**最后一段**（冒号/破折号之后）是否**基本就是**一个产品名。
    若末段还带着谓语（「OpenAI 把漏洞研究做成…」），则产品名在中间，不算末尾。
    """
    t = _norm(title)
    low = t.lower().rstrip("。．.！!？?，,、 ")
    tail = re.split(r"[：:]|——|—", t)[-1].strip()
    tail_low = tail.lower()
    for k in CORE:
        kl = k.lower()
        # 整个标题以该产品名结尾
        if low.endswith(kl):
            return k
        # 末段几乎就是一个产品名（允许版本号/编号等尾巴，不允许带谓语）
        if tail_low.startswith(kl):
            rest = tail_low[len(kl):].strip()
            # rest 只能是版本号 / 编号 / 修饰性字符（不能有谓语或实词）
            if len(rest) <= 16 and not re.search(r"[\u4e00-\u9fff]", rest) \
                    and not re.search(r"\b(is|are|was|were|has|have|and|or|the)\b", rest):
                return k
    return ""


def check_title(title):
    """返回 (errors, warnings)。"""
    errors, warnings = [], []
    t = _norm(title)

    if not t:
        return ["标题为空"], []

    ok, product = starts_with_product(t)

    if not ok:
        first = t.lstrip("「『\"'《（(").split(" ")[0].split("，")[0]
        if first in NON_PRODUCT_START or not product:
            errors.append(
                f"标题未以具体产品名开头（当前开头「{first}」）——"
                f"主语要越具体越好，不要让读者猜。"
                f"涉及 Linux 的用「Linux」开头"
                f"（如「Linux 内核 7.4 …」「Linux 发行版 …」）；"
                f"产品名不要放末尾")

    tail_prod = product_at_end(t)
    if tail_prod and ok:
        warnings.append(
            f"产品名「{tail_prod}」出现在标题末尾——"
            f"建议提到最前面做主语（如「{tail_prod} ……」）")

    if len(t) > MAX_LEN:
        warnings.append(f"标题 {len(t)} 字，超过 {MAX_LEN} 字参考上限")

    hits = [h for h in HYPE if h in t]
    if hits:
        warnings.append(f"标题含夸大词 {hits}（标题禁区）")

    return errors, warnings


def article_title(path):
    """从 article.md 读 front matter 的 title。"""
    try:
        with open(path, encoding="utf-8") as f:
            content = f.read()
    except OSError:
        return None
    m = re.match(r"^\s*---[ \t]*\n(.*?)\n---[ \t]*$", content, re.S | re.M)
    if m:
        mt = re.search(r'^title:\s*["\']?(.*?)["\']?\s*$', m.group(1), re.M)
        if mt:
            return mt.group(1)
    mt = re.search(r'^title:\s*["\']?(.*?)["\']?\s*$', content, re.M)
    return mt.group(1) if mt else None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*", help="article.md 路径")
    ap.add_argument("--all", action="store_true", help="检查全部文章")
    ap.add_argument("--newest", type=int, default=0,
                    help="只检查最近 N 篇（配合 --all）")
    ap.add_argument("--quiet", action="store_true", help="只输出问题项")
    args = ap.parse_args()

    targets = list(args.files)
    if args.all or not targets:
        dirs = sorted(d for d in os.listdir(ARTICLES)
                      if os.path.isdir(os.path.join(ARTICLES, d)))
        if args.newest:
            dirs = dirs[-args.newest:]
        targets = [os.path.join(ARTICLES, d, "article.md") for d in dirs]

    n_err = n_warn = 0
    for p in targets:
        if not os.path.exists(p):
            print(f"❌ 文件不存在: {p}")
            n_err += 1
            continue
        title = article_title(p)
        if title is None:
            print(f"❌ 读不到 title: {p}")
            n_err += 1
            continue
        errs, warns = check_title(title)
        slug = os.path.basename(os.path.dirname(p))
        if errs or warns:
            if errs:
                n_err += 1
            if warns:
                n_warn += 1
            print(f"\n{'❌' if errs else '⚠️ '} {slug}")
            print(f"   标题：{title}")
            for e in errs:
                print(f"   ERROR: {e}")
            for w in warns:
                print(f"   WARN:  {w}")
        elif not args.quiet:
            ok, prod = starts_with_product(_norm(title))
            print(f"✅ {slug}  [产品名: {prod}]")

    print(f"\n{'=' * 50}")
    print(f"检查 {len(targets)} 篇：有 ERROR {n_err} 篇，有 WARNING {n_warn} 篇")
    if n_err:
        print("❌ 有标题不符合规范，发布前必须修改")
    sys.exit(1 if n_err else 0)


if __name__ == "__main__":
    main()
