"""v1 bundle, job and branch commands. Imported only for legacy requests."""


def main(command):
    if command == 'setup':
        from tools import preferences
        preferences.main()
    elif command == 'check':
        from tools import bundle_manifest
        bundle_manifest.check_main()
    elif command in ('storage', 'cleanup'):
        from tools import storage
        storage.main(command)
    elif command == 'branch':
        from tools import branch
        branch.main()
    elif command == 'render':
        from tools import cloud_render
        cloud_render.main()
    else:
        from tools import jobs
        jobs.main(command)
