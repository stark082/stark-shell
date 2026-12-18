"""Narrow, reversible migrations for existing settings of one plugin instance."""
import copy

from stark_manager import Error


def migrate(config, plugin_id, changes, reverse=False):
    result = copy.deepcopy(config)
    applied = []
    if not changes:
        return result, applied
    entries = list(result.get('plugins', []))
    for items in result.get('bar', {}).get('layout', {}).values():
        entries.extend(items)
    matches = [e for e in entries if isinstance(e, dict) and e.get('id') == plugin_id]
    if len(matches) != 1:
        raise Error('Cannot uniquely locate plugin settings for ' + plugin_id)
    entry = matches[0]
    for change in reversed(changes) if reverse else changes:
        key = change['key']
        if not isinstance(key, str) or not key or key in {'id','position','section','layout','enabled','name'}:
            raise Error(f'Invalid managed setting for {plugin_id}: {key}')
        old, new = change['from'], change['to']
        if reverse:
            old, new = new, old
        # An absent option continues to use its default. Never add it to the file.
        if key not in entry or entry[key] == new:
            continue
        if entry[key] != old:
            raise Error(f'User changed {plugin_id}.{key}. Settings migration deferred.')
        entry[key] = copy.deepcopy(new)
        applied.append({'key': key, 'from': old, 'to': new})
    return result, applied

