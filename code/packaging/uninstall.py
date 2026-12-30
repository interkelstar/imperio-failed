"""Called before removal by the current user's MSI, never during an upgrade."""


if __name__ == '__main__':
    from desk_preferences import sign_in

    try:
        sign_in(False)
    except PermissionError:
        # A foreign or user-replaced shortcut must survive removal.
        pass
