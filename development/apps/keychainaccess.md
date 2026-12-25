# Keychain Access

Source: `apps/keychainaccess/src/main.m`. Bundle id `com.apple.keychainaccess`.

## The original

Window 877 x 533: a floating sidebar (login, Local Items, System, System Roots), a toolbar with Add Item, Info and search, a row of categories, a summary box and a table (Name, Kind, Date Modified, Expires, Keychain).

## Ours

Same layout and menus. Items come from `SecItemCopyMatching` (attributes only); "Show password" reads the secret, so Security asks the user. Lock uses `SecKeychainLock`.

On pearOS the list is empty: there are no keychain files.

```sh
Keychain Access --selftest
```

Missing (disabled): creating, importing, exporting and deleting items and keychains, Secure Note editing, Keychain First Aid, Settings, access control, item and lock icons.
