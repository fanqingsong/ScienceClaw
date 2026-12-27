"""Search, preview, and install skills from the skills.sh hub (GitHub sources only)."""
from __future__ import annotations

import asyncio
import io
import os
import re
import shutil
import tempfile
import zipfile
from contextlib import asynccontextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import Any, AsyncIterator, Dict, Iterable, List, Optional, Set

import httpx
import yaml
from loguru import logger

SKILLS_SEARCH_URL = "https://skills.sh/api/search"
GITHUB_ZIP_URL = "https://codeload.github.com/{owner}/{repo}/zip/HEAD"
GITHUB_SOURCE_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
SKILL_ID_RE = re.compile(r"^[A-Za-z0-9._-]+$")
SKIP_DIR_NAMES = {"node_modules", ".git", "dist", "build", "__pycache__"}
MAX_ZIP_BYTES = 50 * 1024 * 1024
MAX_SKILL_MD_BYTES = 512 * 1024
HTTP_TIMEOUT = 60.0
SEARCH_LIMIT = 10
USER_AGENT = "ScienceClaw"


class HubError(Exception):
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


@dataclass
class LocatedSkill:
    name: str
    dir_name: str
    description: str
    skill_md: str
    path: Path


def is_github_source(source: str) -> bool:
    return bool(GITHUB_SOURCE_RE.fullmatch((source or "").strip()))


def is_valid_skill_id(skill: str) -> bool:
    value = (skill or "").strip()
    return bool(value) and value not in {".", ".."} and bool(SKILL_ID_RE.fullmatch(value))


def _parse_frontmatter(skill_md: Path) -> Dict[str, str]:
    result = {"name": skill_md.parent.name, "description": ""}
    try:
        text = skill_md.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return result
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n", text, re.DOTALL)
    if not match:
        return result
    try:
        data = yaml.safe_load(match.group(1))
    except Exception:
        return result
    if isinstance(data, dict):
        name = data.get("name")
        description = data.get("description")
        if isinstance(name, str) and name.strip():
            result["name"] = name.strip()
        if isinstance(description, str):
            result["description"] = description
    return result


def _iter_skill_dirs(root: Path, max_depth: int = 5) -> Iterable[Path]:
    root = root.resolve()

    def walk(current: Path, depth: int) -> Iterable[Path]:
        if depth > max_depth:
            return
        skill_md = current / "SKILL.md"
        if skill_md.is_file():
            yield current
        try:
            children = list(current.iterdir())
        except OSError:
            return
        for child in children:
            if not child.is_dir() or child.name in SKIP_DIR_NAMES:
                continue
            yield from walk(child, depth + 1)

    yield from walk(root, 0)


def find_skill_in_repo(repo_root: Path, skill_id: str) -> Optional[LocatedSkill]:
    needle = skill_id.strip().lower()
    dir_matches: List[LocatedSkill] = []
    name_matches: List[LocatedSkill] = []
    for skill_dir in _iter_skill_dirs(repo_root):
        skill_md_path = skill_dir / "SKILL.md"
        try:
            if skill_md_path.stat().st_size > MAX_SKILL_MD_BYTES:
                continue
            skill_md = skill_md_path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        meta = _parse_frontmatter(skill_md_path)
        located = LocatedSkill(
            name=meta["name"],
            dir_name=skill_dir.name,
            description=meta["description"],
            skill_md=skill_md,
            path=skill_dir,
        )
        if skill_dir.name.lower() == needle:
            dir_matches.append(located)
        elif located.name.lower() == needle:
            name_matches.append(located)
    if dir_matches:
        return dir_matches[0]
    if name_matches:
        return name_matches[0]
    return None


def _safe_extract_zip(zip_bytes: bytes, dest: Path) -> Path:
    dest = dest.resolve()
    try:
        zf = zipfile.ZipFile(io.BytesIO(zip_bytes))
    except zipfile.BadZipFile as exc:
        raise HubError(422, "Skill content is invalid") from exc

    with zf:
        for info in zf.infolist():
            target = (dest / info.filename).resolve()
            if target != dest and not str(target).startswith(str(dest) + os.sep):
                raise HubError(422, "Skill content is invalid")
        zf.extractall(dest)

    children = [p for p in dest.iterdir() if p.name != "__MACOSX"]
    if len(children) == 1 and children[0].is_dir():
        return children[0]
    return dest


def _http_headers() -> Dict[str, str]:
    return {"User-Agent": USER_AGENT, "Accept": "application/json, application/zip, */*"}


async def search_hub_skills(query: str, installed_names: Set[str]) -> Dict[str, Any]:
    q = (query or "").strip()
    if len(q) < 2:
        return {"query": q, "results": []}

    try:
        async with httpx.AsyncClient(timeout=20.0, follow_redirects=True, headers=_http_headers()) as client:
            response = await client.get(SKILLS_SEARCH_URL, params={"q": q, "limit": SEARCH_LIMIT})
    except httpx.TimeoutException as exc:
        raise HubError(502, "Online skill search failed, please try again later") from exc
    except httpx.HTTPError as exc:
        raise HubError(502, "Online skill search failed, please try again later") from exc

    if response.status_code >= 400:
        raise HubError(502, "Online skill search failed, please try again later")

    try:
        payload = response.json()
    except ValueError as exc:
        raise HubError(502, "Online skill search failed, please try again later") from exc

    installed_lower = {name.lower() for name in installed_names if name}
    results: List[Dict[str, Any]] = []
    for item in payload.get("skills") or []:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name") or item.get("skillId") or "").strip()
        skill_id = str(item.get("skillId") or name).strip()
        source = str(item.get("source") or "").strip()
        skill_key = str(item.get("id") or f"{source}/{skill_id}").strip()
        if not name or not source or not skill_id:
            continue
        github = is_github_source(source)
        installed = name.lower() in installed_lower or skill_id.lower() in installed_lower
        results.append({
            "name": name,
            "skill_id": skill_id,
            "source": source,
            "installs": int(item.get("installs") or 0),
            "id": skill_key,
            "url": f"https://skills.sh/{skill_key}",
            "github": github,
            "installed": installed,
            "installable": github and not installed and is_valid_skill_id(skill_id),
        })
    results.sort(key=lambda row: row["installs"], reverse=True)
    return {"query": q, "results": results}


async def _download_github_zip(owner: str, repo: str) -> bytes:
    url = GITHUB_ZIP_URL.format(owner=owner, repo=repo)
    try:
        async with httpx.AsyncClient(timeout=HTTP_TIMEOUT, follow_redirects=True, headers=_http_headers()) as client:
            async with client.stream("GET", url) as response:
                if response.status_code == 404:
                    raise HubError(404, "Skill not found")
                if response.status_code >= 400:
                    raise HubError(502, "Install failed, please try again later")
                chunks: List[bytes] = []
                total = 0
                async for chunk in response.aiter_bytes():
                    total += len(chunk)
                    if total > MAX_ZIP_BYTES:
                        raise HubError(422, "Skill content is invalid")
                    chunks.append(chunk)
    except HubError:
        raise
    except httpx.TimeoutException as exc:
        raise HubError(502, "Install failed, please try again later") from exc
    except httpx.HTTPError as exc:
        raise HubError(502, "Install failed, please try again later") from exc
    return b"".join(chunks)


def _validate_github_request(source: str, skill: str) -> tuple[str, str, str, str]:
    source = (source or "").strip()
    skill = (skill or "").strip()
    if not is_github_source(source):
        raise HubError(400, "Only GitHub skills can be installed")
    if not is_valid_skill_id(skill):
        raise HubError(400, "Invalid skill name")
    owner, repo = source.split("/", 1)
    return source, skill, owner, repo


@asynccontextmanager
async def locate_github_skill(source: str, skill: str) -> AsyncIterator[LocatedSkill]:
    source, skill, owner, repo = _validate_github_request(source, skill)
    zip_bytes = await _download_github_zip(owner, repo)
    tmp = tempfile.TemporaryDirectory(prefix="skill-hub-")
    try:
        repo_root = await asyncio.to_thread(_safe_extract_zip, zip_bytes, Path(tmp.name))
        located = await asyncio.to_thread(find_skill_in_repo, repo_root, skill)
        if located is None:
            raise HubError(404, "Skill not found")
        if not (located.path / "SKILL.md").is_file():
            raise HubError(422, "Skill content is invalid")
        yield located
    finally:
        tmp.cleanup()


async def preview_hub_skill(source: str, skill: str) -> Dict[str, Any]:
    source, skill, owner, repo = _validate_github_request(source, skill)
    async with locate_github_skill(source, skill) as located:
        return {
            "name": located.name,
            "skill_id": skill,
            "source": source,
            "description": located.description,
            "skill_md": located.skill_md,
            "github_url": f"https://github.com/{owner}/{repo}",
        }


def _install_dir_name(skill_id: str, located: LocatedSkill) -> str:
    for candidate in (skill_id, located.dir_name, located.name):
        if is_valid_skill_id(candidate):
            return candidate
    raise HubError(400, "Invalid skill name")


async def install_hub_skill(
    source: str,
    skill: str,
    skills_dir: str,
    installed_names: Set[str],
) -> Dict[str, Any]:
    source, skill, _owner, _repo = _validate_github_request(source, skill)
    installed_lower = {name.lower() for name in installed_names if name}
    if skill.lower() in installed_lower:
        raise HubError(409, "A skill with this name already exists")

    async with locate_github_skill(source, skill) as located:
        dir_name = _install_dir_name(skill, located)
        if dir_name.lower() in installed_lower or located.name.lower() in installed_lower:
            raise HubError(409, "A skill with this name already exists")

        dest_root = Path(skills_dir)
        dest_root.mkdir(parents=True, exist_ok=True)
        dest = dest_root / dir_name
        dest_resolved = dest.resolve()
        root_resolved = dest_root.resolve()
        if dest_resolved != root_resolved and not str(dest_resolved).startswith(str(root_resolved) + os.sep):
            raise HubError(400, "Invalid skill name")
        if dest.exists():
            raise HubError(409, "A skill with this name already exists")

        def _copy() -> None:
            shutil.copytree(located.path, dest)

        try:
            await asyncio.to_thread(_copy)
        except Exception as exc:
            if dest.exists():
                shutil.rmtree(dest, ignore_errors=True)
            logger.exception("install_hub_skill copy failed")
            raise HubError(502, "Install failed, please try again later") from exc

        if not (dest / "SKILL.md").is_file():
            shutil.rmtree(dest, ignore_errors=True)
            raise HubError(422, "Skill content is invalid")

        logger.info(f"[Skills] Installed hub skill '{dir_name}' from {source}@{skill} to {dest}")
        return {"skill_name": dir_name, "installed": True}
