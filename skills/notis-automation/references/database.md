### Trigger type: database (Notis record change)

Fires when records in a native Notis database are added or changed. Resolve `database_id` and `property_id`s with `LOCAL_NOTIS_DATABASE_LIST_DATABASES` / `LOCAL_NOTIS_DATABASE_GET_DATABASE` (see `notis-query`).

Config `{database_id, root}`: `root` is a condition tree. Each condition's `event` is `page_added`, `any_property_edited`, or `property_edited` (needs `property_id` + `comparator`). Comparators depend on the property kind (`equals`, `changed_from_to`, `contains`, `greater_than`, `before`…); `changed_from_to` needs `from_value` + `to_value`, others need `value`.

```json
{
  "trigger_type": "database",
  "name": "Notify on task done",
  "prompt": "A task was just marked Done. Run /task-followup to add a note and check for follow-ups.",
  "database_trigger_config": {
    "database_id": "tasks-db-id",
    "root": {"kind": "group", "operator": "and", "children": [
      {"kind": "condition", "event": "property_edited", "property_id": "prop_status",
       "comparator": "changed_from_to", "from_value": "In Progress", "to_value": "Done"}]}
  }
}
```
