#!/usr/bin/env python3
"""Prepare the pinned nxnative source and build the title from local inputs."""
import argparse
import base64
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parent
CONFIG = json.loads((ROOT / 'port.json').read_text())
UPSTREAM = 'https://github.com/seedds/nxnative.git'
REVISION = '7f50222003e4270e3655d4f798e85744d390edf0'


def run(*args, cwd=None, env=None):
    subprocess.run(args, check=True, cwd=cwd, env=env)


def prepare():
    source = ROOT / '.work' / 'nxnative'
    ready = source / '.git' / 'local-port-ready'
    if ready.is_file():
        return source
    if source.exists():
        raise SystemExit(f'Incomplete checkout at {source}. Move that checkout aside before retrying.')
    source.mkdir(parents=True)
    run('git', 'init', '--quiet', str(source))
    run('git', 'fetch', '--quiet', '--depth=1', os.environ.get('NX_NATIVE_SOURCE', UPSTREAM), REVISION, cwd=source)
    run('git', 'checkout', '--quiet', '--detach', 'FETCH_HEAD', cwd=source)
    run('git', 'apply', '--check', str(ROOT / 'port.patch'), cwd=source)
    run('git', 'apply', str(ROOT / 'port.patch'), cwd=source)
    profile = ROOT / 'profile'
    if profile.is_dir():
        shutil.copytree(profile, source / 'dm' / 'games' / CONFIG['title_id'], dirs_exist_ok=True)
    # A generated 1 by 1 placeholder, replaced by live Metal textures.
    (source / 'dm/visionos/StereoPlaceholder.png').write_bytes(base64.b64decode(
        'iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGNgYGAAAAAEAAH2FzhVAAAAAElFTkSuQmCC'))
    ready.touch()
    return source


def build_tools(source):
    dotnet = shutil.which('dotnet')
    if not dotnet:
        raise SystemExit('Install the .NET 10 SDK first.')
    env = os.environ.copy()
    runtimes = subprocess.check_output([dotnet, '--list-runtimes'], text=True)
    for line in runtimes.splitlines():
        if line.startswith('Microsoft.NETCore.App 10.'):
            runtime_path = Path(line.rpartition(' [')[2].removesuffix(']'))
            env.setdefault('DOTNET_ROOT_ARM64', str(runtime_path.parent.parent))
            break
    else:
        raise SystemExit('Install the arm64 .NET 10 runtime first.')
    tools = source / 'dm/gfx/tools'
    run(dotnet, 'publish', str(tools / 'dmsh_xlate'), '-c', 'Release', '-r', 'osx-arm64',
        '--self-contained', 'false', '-o', str(tools / 'dmsh_xlate_bin'), cwd=source, env=env)
    run('python3', str(tools / 'tool_lock.py'), '--update-lock', cwd=source, env=env)
    run('python3', str(tools / 'dmsh_chain.py'), '--header', cwd=source, env=env)
    run('python3', str(tools / 'tool_lock.py'), '--check-tools', cwd=source, env=env)
    return env


def build(args):
    if args.platform == 'visionos' and not CONFIG['visionos']:
        raise SystemExit('This repository documents the iOS and Mac build for this title.')
    source = prepare()
    game = args.game_folder.expanduser().resolve(strict=True)
    keys = args.keys.expanduser().resolve(strict=True)
    work = (args.work_dir.expanduser().resolve() if args.work_dir else game / f"{CONFIG['slug']}-work")
    env = build_tools(source)
    env['IOS_PULL'] = '1'
    capture_patch = ROOT / 'capture-map.patch'
    if capture_patch.is_file() and env.get('DM_NVN_CAPTURE'):
        patched = subprocess.run(['git', 'apply', '--quiet', '--reverse', '--check', str(capture_patch)], cwd=source)
        if patched.returncode:
            run('git', 'apply', str(capture_patch), cwd=source)
    packer = source / 'scripts/build_ipa_from_nsp.py'
    common = ['python3', str(packer), str(game), '-k', str(keys), '--title-id', CONFIG['title_id'],
              '--package', CONFIG['package'], '--work-dir', str(work), '--keep-extracted']
    if args.platform in ('ios', 'mac'):
        platform = 'mac-app' if args.platform == 'mac' else 'ios'
        identity = ['--bundle-id', args.bundle_id] if args.bundle_id else []
        run(*common, '--platform', platform, '--app-name', CONFIG['name'], *identity, *args.extra, cwd=source, env=env)
        return
    run(*common, '--platform', 'mac', *args.extra, cwd=source, env=env)
    package = CONFIG['package']
    extracted = work / 'extract' / package
    romfs = extracted / 'RomFS.img'
    if not romfs.is_file():
        romfs = extracted / 'RomFS'
    shaders = work / 'visionos-shaders'
    env.update(DM_GAME=CONFIG['title_id'], XROSOUT=str(shaders), DMSH_TARGETS='ios', DMSH_IOS_PULL='1')
    # The prepared build uses the tables in the pinned title profile.
    run('python3', str(source / 'dm/gfx/tools/dmsh_build.py'), str(work / 'shader/pkg'),
        str(work / 'visionos-shader-cache'), cwd=source, env=env)
    env.update(GAME=CONFIG['title_id'], W=str(work), PATCHED=str(work / f'patched_{package}'),
               ROMFS=str(romfs), MSL_XROS=str(shaders), GFXAPI='nvn', CONTROL=str(extracted / 'control.nacp'),
               DM_DISPLAY_NAME=CONFIG['name'], DM_BUNDLE_ID=args.bundle_id or f"org.nxnative.vision.{CONFIG['title_id'].lower()}")
    env['AOC'] = str(work / 'aoc') if (work / 'aoc').is_dir() else ''
    run('bash', str(source / 'dm/ios/tools/build_ipa.sh'), '--prepare-visionos', cwd=source, env=env)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest='action', required=True)
    sub.add_parser('prepare', help='fetch and patch nxnative source')
    sub.add_parser('tools', help='prepare source and compile the shader translator')
    build_parser = sub.add_parser('build', help='build a local app or prepare the visionOS Xcode project')
    build_parser.add_argument('platform', choices=('ios', 'mac', 'visionos'))
    build_parser.add_argument('game_folder', type=Path)
    build_parser.add_argument('keys', type=Path)
    build_parser.add_argument('--work-dir', type=Path)
    build_parser.add_argument('--bundle-id', help='override the bundle identifier')
    args, extra = cli.parse_known_args()
    if extra and args.action != 'build':
        cli.error('extra arguments are only accepted by build')
    if args.action == 'prepare':
        print(prepare())
    elif args.action == 'tools':
        build_tools(prepare())
    else:
        args.extra = extra
        build(args)


if __name__ == '__main__':
    main()
