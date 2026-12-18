"""ADM-04, NFR-08 (R0-16, #549): zaxira, shifrlash (age), tiklash va deploy skriptlari.

Haqiqiy bash soxta `docker`, `curl` va `age` bilan ishga tushadi (CI runner'da `age` yo'q;
soxta `age` shifrlangan faylni `FAKE-AGE <qabul qiluvchilar>` sarlavhasi bilan belgilaydi).
"""

from __future__ import annotations

import os
import subprocess
import time
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
DEPLOY = ROOT / "deploy"

FAKE_DOCKER = """#!/usr/bin/env bash
echo "docker $*" >> "$FAKE_LOG"
case "$*" in
  *"pg_dump"*)
    [ "${FAKE_DUMP_FAIL:-0}" = "1" ] && exit 1
    printf '%s' "${FAKE_DUMP_BODY-PGDMP-DUMP-BYTES}" ;;
  *"pg_restore"*) cat > "$FAKE_RESTORE_STDIN" ;;
  *"ps --status running"*) echo db ;;
esac
exit 0
"""
FAKE_CURL = '#!/usr/bin/env bash\necho "curl $*" >> "$FAKE_LOG"\nexit 0\n'
# Soxta age: `age -r R... -o OUT` (stdin -> OUT) va `age -d -i KEY [-o OUT] [FAYL]`.
FAKE_AGE = """#!/usr/bin/env bash
echo "age $*" >> "$FAKE_LOG"
decrypt=0; out=""; key=""; recips=""; input="-"
while [ $# -gt 0 ]; do
  case "$1" in
    -d) decrypt=1 ;;
    -r) recips="$recips $2"; shift ;;
    -i) key="$2"; shift ;;
    -o) out="$2"; shift ;;
    *) input="$1" ;;
  esac
  shift
done
if [ "$decrypt" = 1 ]; then
  [ "$(cat "$key")" = "AGE-SECRET-KEY-FAKE" ] || { echo "age: no identity matched" >&2; exit 1; }
  data="$(cat "$input")"
  case "$data" in FAKE-AGE*) ;; *) echo "age: not an age file" >&2; exit 1 ;; esac
  body="${data#*$'\\n'}"
  if [ -n "$out" ]; then printf '%s' "$body" > "$out"; else printf '%s' "$body"; fi
else
  [ -n "$recips" ] || { echo "age: missing recipients" >&2; exit 1; }
  { printf 'FAKE-AGE%s\\n' "$recips"; cat; } > "$out"
fi
"""
RECIPIENT = "age1" + "q" * 58
RECIPIENT_2 = "age1" + "z" * 58


@pytest.fixture
def sandbox(tmp_path: Path) -> dict[str, str]:
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for name, body in (("docker", FAKE_DOCKER), ("curl", FAKE_CURL), ("age", FAKE_AGE)):
        script = bin_dir / name
        script.write_text(body)
        script.chmod(0o755)
    env_file = tmp_path / "env"
    env_file.write_text(
        f"SITE_ADDRESS=mlab.example.uz\nPOSTGRES_PASSWORD=x\nBACKUP_AGE_RECIPIENT={RECIPIENT}\n"
    )
    env_file.chmod(0o600)
    backups = tmp_path / "backups"
    return {
        "PATH": f"{bin_dir}:{os.environ['PATH']}",
        "MLAB_ENV_FILE": str(env_file),
        "MLAB_BACKUP_DIR": str(backups),
        "FAKE_LOG": str(tmp_path / "log"),
        "FAKE_RESTORE_STDIN": str(tmp_path / "restored"),
        "SMOKE_PAUSE": "0",
        "SMOKE_ATTEMPTS": "1",
        "HOME": str(tmp_path),
        "TMP_PATH": str(tmp_path),
    }


def run(script: str, *args: str, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["bash", str(DEPLOY / script), *args],  # noqa: S607
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def dumps(env: dict[str, str]) -> list[Path]:
    return sorted(Path(env["MLAB_BACKUP_DIR"]).glob("db-*.dump.age"))


def plaintext_files(env: dict[str, str]) -> list[Path]:
    backups = Path(env["MLAB_BACKUP_DIR"])
    return [p for p in backups.glob("*") if not p.name.endswith(".age")] if backups.exists() else []


def set_env_file(env: dict[str, str], body: str) -> None:
    path = Path(env["MLAB_ENV_FILE"])
    path.write_text(body)
    path.chmod(0o600)


def identity(env: dict[str, str], body: str = "AGE-SECRET-KEY-FAKE") -> str:
    key = Path(env["TMP_PATH"]) / "usb" / "mlab-backup.key"
    key.parent.mkdir(exist_ok=True)
    key.write_text(body)
    key.chmod(0o600)
    return str(key)


def encrypted_backup(env: dict[str, str], body: str = "PGDMP-OLD-STATE") -> Path:
    path = Path(env["MLAB_BACKUP_DIR"]) / "db-test.dump.age"
    path.parent.mkdir(exist_ok=True)
    path.write_text(f"FAKE-AGE {RECIPIENT}\n{body}")
    return path


def test_adm_04_backup_creates_private_encrypted_dump(sandbox: dict[str, str]) -> None:
    result = run("backup.sh", "backup", env=sandbox)
    assert result.returncode == 0, result.stderr
    (dump,) = dumps(sandbox)
    # #549: shifrlangan, ochiq kalit .env dagi BACKUP_AGE_RECIPIENT
    assert dump.read_text() == f"FAKE-AGE {RECIPIENT}\nPGDMP-DUMP-BYTES"
    assert oct(dump.stat().st_mode & 0o777) == "0o600"  # faqat egasi o'qiydi
    assert plaintext_files(sandbox) == []  # ochiq .dump ham, .part ham diskda qolmaydi


def test_adm_04_backup_requires_age_recipient(sandbox: dict[str, str]) -> None:
    set_env_file(sandbox, "SITE_ADDRESS=mlab.example.uz\nPOSTGRES_PASSWORD=x\n")
    result = run("backup.sh", "backup", env=sandbox)
    assert result.returncode != 0
    assert "BACKUP_AGE_RECIPIENT" in result.stderr
    assert not Path(sandbox["FAKE_LOG"]).exists()  # pg_dump umuman chaqirilmagan (fail fast)
    assert not Path(sandbox["MLAB_BACKUP_DIR"]).exists()


@pytest.mark.parametrize(
    "bad",
    [
        "",
        "AGE-SECRET-KEY-1QQQQ",  # yopiq kalit serverga yozilmasin
        "age1short",
        "age1" + "q" * 57 + "b",  # bech32 da 'b' yo'q
        "ssh-rsa AAAA",
        f"{RECIPIENT};id",
    ],
)
def test_adm_04_backup_rejects_invalid_recipient(sandbox: dict[str, str], bad: str) -> None:
    set_env_file(sandbox, f"SITE_ADDRESS=mlab.example.uz\nBACKUP_AGE_RECIPIENT={bad}\n")
    result = run("backup.sh", "backup", env=sandbox)
    assert result.returncode != 0
    assert "BACKUP_AGE_RECIPIENT" in result.stderr
    assert not Path(sandbox["FAKE_LOG"]).exists()


def test_adm_04_backup_supports_several_recipients(sandbox: dict[str, str]) -> None:
    # Ikkinchi kalit (masalan, zaxira kaliti) — vergul bilan; har biri alohida -r.
    set_env_file(sandbox, f"BACKUP_AGE_RECIPIENT={RECIPIENT},{RECIPIENT_2}\n")
    result = run("backup.sh", "backup", env=sandbox)
    assert result.returncode == 0, result.stderr
    (dump,) = dumps(sandbox)
    assert dump.read_text().startswith(f"FAKE-AGE {RECIPIENT} {RECIPIENT_2}\n")


def test_adm_04_process_env_recipient_overrides_env_file(sandbox: dict[str, str]) -> None:
    result = run("backup.sh", "backup", env={**sandbox, "BACKUP_AGE_RECIPIENT": RECIPIENT_2})
    assert result.returncode == 0, result.stderr
    (dump,) = dumps(sandbox)
    assert dump.read_text().startswith(f"FAKE-AGE {RECIPIENT_2}\n")


def test_adm_04_failed_encryption_leaves_no_file(sandbox: dict[str, str], tmp_path: Path) -> None:
    (tmp_path / "bin" / "age").write_text("#!/usr/bin/env bash\ncat >/dev/null\nexit 1\n")
    result = run("backup.sh", "backup", env=sandbox)
    assert result.returncode != 0
    assert dumps(sandbox) == []
    assert plaintext_files(sandbox) == []


def test_adm_04_failed_dump_leaves_no_file(sandbox: dict[str, str]) -> None:
    result = run("backup.sh", "backup", env={**sandbox, "FAKE_DUMP_FAIL": "1"})
    assert result.returncode != 0
    assert dumps(sandbox) == []
    assert plaintext_files(sandbox) == []


@pytest.mark.parametrize("body", ["", "PGD", "not a dump"])
def test_adm_04_empty_or_foreign_dump_is_rejected(sandbox: dict[str, str], body: str) -> None:
    # Shifrlangan fayl bo'sh dump'da ham bo'sh emas — shuning uchun pg_dump sarlavhasi tekshiriladi.
    result = run("backup.sh", "backup", env={**sandbox, "FAKE_DUMP_BODY": body})
    assert result.returncode != 0
    assert dumps(sandbox) == []
    assert plaintext_files(sandbox) == []


def test_adm_04_retention_deletes_only_old_dumps(sandbox: dict[str, str]) -> None:
    backups = Path(sandbox["MLAB_BACKUP_DIR"])
    backups.mkdir()
    old = backups / "db-20200101-000000.dump.age"
    old_plain = backups / "db-20200102-000000.dump"  # #549 dan oldingi shifrlanmagan zaxira
    recent = backups / "db-20991231-000000.dump.age"
    foreign = backups / "notes.txt"
    for path in (old, old_plain, recent, foreign):
        path.write_text("x")
    long_ago = time.time() - 40 * 86400
    for path in (old, old_plain, foreign):
        os.utime(path, (long_ago, long_ago))
    result = run("backup.sh", "backup", env={**sandbox, "MLAB_BACKUP_KEEP_DAYS": "14"})
    assert result.returncode == 0, result.stderr
    assert not old.exists()
    assert not old_plain.exists()  # eski ochiq zaxiralar ham muddati o'tgach o'chadi
    assert recent.exists()
    assert foreign.exists()  # boshqa fayllarga tegilmaydi
    assert len(dumps(sandbox)) == 2


def test_adm_04_invalid_retention_rejected(sandbox: dict[str, str]) -> None:
    for bad in ("0", "abc", "-1"):
        result = run("backup.sh", "backup", env={**sandbox, "MLAB_BACKUP_KEEP_DAYS": bad})
        assert result.returncode != 0
    assert dumps(sandbox) == []


def test_adm_04_restore_requires_explicit_confirmation(sandbox: dict[str, str]) -> None:
    dump = encrypted_backup(sandbox)
    result = run("backup.sh", "restore", str(dump), "--identity", identity(sandbox), env=sandbox)
    assert result.returncode != 0
    assert "--yes" in result.stderr
    assert not Path(sandbox["FAKE_RESTORE_STDIN"]).exists()


def test_adm_04_restore_decrypts_after_backing_up_current_state(sandbox: dict[str, str]) -> None:
    dump = encrypted_backup(sandbox)
    key = identity(sandbox)
    result = run("backup.sh", "restore", str(dump), "--identity", key, "--yes", env=sandbox)
    assert result.returncode == 0, result.stderr
    assert Path(sandbox["FAKE_RESTORE_STDIN"]).read_text() == "PGDMP-OLD-STATE"
    assert len(dumps(sandbox)) == 2  # tiklashdan oldingi holat ham (shifrlangan) saqlangan
    assert plaintext_files(sandbox) == []  # deshifrlangan dump diskka yozilmaydi
    log = Path(sandbox["FAKE_LOG"]).read_text().splitlines()
    verify = next(i for i, ln in enumerate(log) if ln.startswith("age -d") and "/dev/null" in ln)
    pre_backup = next(i for i, ln in enumerate(log) if "pg_dump" in ln)
    # #548: worker va beat ham to'xtaydi (tiklash paytida bazaga yozmasin), oxirida hammasi qaytadi.
    stop = next(i for i, ln in enumerate(log) if " stop caddy web worker beat" in ln)
    restore = next(i for i, ln in enumerate(log) if "pg_restore" in ln)
    start = next(i for i, ln in enumerate(log) if " up -d web worker beat caddy" in ln)
    assert verify < pre_backup < stop < restore < start
    assert any(ln.startswith("curl") and "/readyz" in ln for ln in log)


def test_adm_04_restore_flags_in_any_order(sandbox: dict[str, str]) -> None:
    dump = encrypted_backup(sandbox)
    key = identity(sandbox)
    result = run("backup.sh", "restore", str(dump), "--yes", "--identity", key, env=sandbox)
    assert result.returncode == 0, result.stderr
    assert Path(sandbox["FAKE_RESTORE_STDIN"]).read_text() == "PGDMP-OLD-STATE"


def test_adm_04_restore_encrypted_requires_identity(sandbox: dict[str, str]) -> None:
    dump = encrypted_backup(sandbox)
    result = run("backup.sh", "restore", str(dump), "--yes", env=sandbox)
    assert result.returncode != 0
    assert "--identity" in result.stderr
    assert not Path(sandbox["FAKE_LOG"]).exists()  # hech narsa to'xtatilmagan


def test_adm_04_restore_missing_identity_file(sandbox: dict[str, str]) -> None:
    dump = encrypted_backup(sandbox)
    result = run(
        "backup.sh", "restore", str(dump), "--identity", "/nonexistent.key", "--yes", env=sandbox
    )
    assert result.returncode != 0
    assert not Path(sandbox["FAKE_LOG"]).exists()


def test_adm_04_restore_with_wrong_key_stops_before_touching_services(
    sandbox: dict[str, str],
) -> None:
    dump = encrypted_backup(sandbox)
    key = identity(sandbox, "AGE-SECRET-KEY-WRONG")
    result = run("backup.sh", "restore", str(dump), "--identity", key, "--yes", env=sandbox)
    assert result.returncode != 0
    assert "deshifrlab bo'lmadi" in result.stderr
    log = Path(sandbox["FAKE_LOG"]).read_text()
    assert "docker" not in log  # zaxira, stop va pg_restore — hech biri boshlanmagan
    assert not Path(sandbox["FAKE_RESTORE_STDIN"]).exists()


def test_adm_04_restore_legacy_plain_dump_without_identity(sandbox: dict[str, str]) -> None:
    # #549 dan oldingi ochiq .dump zaxiralar ham tiklanadi (o'tish davri).
    dump = Path(sandbox["MLAB_BACKUP_DIR"]) / "db-old.dump"
    dump.parent.mkdir()
    dump.write_text("PGDMP-LEGACY")
    result = run("backup.sh", "restore", str(dump), "--yes", env=sandbox)
    assert result.returncode == 0, result.stderr
    assert Path(sandbox["FAKE_RESTORE_STDIN"]).read_text() == "PGDMP-LEGACY"
    assert "shifrlanmagan" in result.stdout + result.stderr


def test_adm_04_restore_unknown_option_rejected(sandbox: dict[str, str]) -> None:
    dump = encrypted_backup(sandbox)
    result = run("backup.sh", "restore", str(dump), "--force", "--yes", env=sandbox)
    assert result.returncode != 0
    assert not Path(sandbox["FAKE_LOG"]).exists()


def test_adm_04_restore_missing_file(sandbox: dict[str, str]) -> None:
    result = run("backup.sh", "restore", "/nonexistent.dump.age", "--yes", env=sandbox)
    assert result.returncode != 0


def test_adm_04_list_shows_encrypted_and_legacy_dumps(sandbox: dict[str, str]) -> None:
    backups = Path(sandbox["MLAB_BACKUP_DIR"])
    backups.mkdir()
    for name in ("db-1.dump.age", "db-0.dump", "notes.txt"):
        (backups / name).write_text("x")
    result = run("backup.sh", "list", env=sandbox)
    assert result.returncode == 0, result.stderr
    assert "db-1.dump.age" in result.stdout
    assert "db-0.dump" in result.stdout
    assert "notes.txt" not in result.stdout


def test_adm_04_private_key_is_never_stored_by_scripts() -> None:
    # Yopiq kalit faqat tiklash paytida (--identity) beriladi — skriptlarda saqlanmaydi.
    for script in DEPLOY.glob("*.sh"):
        assert "AGE-SECRET-KEY" not in script.read_text(), script.name


def test_adm_04_env_file_with_loose_permissions_rejected(sandbox: dict[str, str]) -> None:
    Path(sandbox["MLAB_ENV_FILE"]).chmod(0o644)
    result = run("backup.sh", "backup", env=sandbox)
    assert result.returncode != 0
    assert "chmod 600" in result.stderr


@pytest.mark.parametrize(
    "tag", ["main", "latest", "good-2026-11-23", "good-2026-11-23-1415-ABC1234", "$(id)", ""]
)
def test_nfr_08_deploy_rejects_non_good_tags(sandbox: dict[str, str], tag: str) -> None:
    result = run("deploy.sh", tag, env=sandbox)
    assert result.returncode != 0
    assert "good-" in result.stderr
    assert not Path(sandbox["FAKE_LOG"]).exists()  # docker umuman chaqirilmagan


def test_nfr_08_smoke_checks_health_and_readiness(sandbox: dict[str, str]) -> None:
    result = run("smoke.sh", env=sandbox)
    assert result.returncode == 0, result.stderr
    log = Path(sandbox["FAKE_LOG"]).read_text()
    assert "https://mlab.example.uz/healthz" in log
    assert "https://mlab.example.uz/readyz" in log
    assert "--resolve mlab.example.uz:443:127.0.0.1" in log


def test_nfr_08_smoke_fails_when_service_down(sandbox: dict[str, str], tmp_path: Path) -> None:
    (tmp_path / "bin" / "curl").write_text("#!/usr/bin/env bash\nexit 22\n")
    result = run("smoke.sh", env=sandbox)
    assert result.returncode != 0


# --- deploy workflow ---


WORKFLOW = yaml.safe_load((ROOT / ".github" / "workflows" / "deploy.yml").read_text())


def test_nfr_08_deploy_workflow_is_manual_with_approval() -> None:
    triggers = WORKFLOW[True] if True in WORKFLOW else WORKFLOW["on"]  # PyYAML: `on` -> True
    assert set(triggers) == {"workflow_dispatch"}
    assert triggers["workflow_dispatch"]["inputs"]["tag"]["required"] is True
    job = WORKFLOW["jobs"]["deploy"]
    assert job["environment"] == "production"
    assert WORKFLOW["permissions"] == {"contents": "read"}
    assert WORKFLOW["concurrency"]["cancel-in-progress"] is False


def test_nfr_08_deploy_workflow_has_no_inline_secrets_or_injection() -> None:
    text = (ROOT / ".github" / "workflows" / "deploy.yml").read_text()
    assert "secrets." not in text
    # `run:` ichiga kirish qiymati qo'yilmaydi (script injection): faqat env orqali.
    for step in WORKFLOW["jobs"]["deploy"]["steps"]:
        assert "${{" not in step["run"]
