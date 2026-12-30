"""Take «Nuestra historia» out of the menu. The page record and its history are kept."""
from django.db import migrations

NOTE = 'Se retiró «Nuestra historia» del menú'


def without_story(items):
    return [row for row in items or [] if row.get('link', {}).get('kind') != 'story']


def retire(apps, schema_editor):
    alias = schema_editor.connection.alias
    Document = apps.get_model('cms', 'ContentDocument')
    Publication = apps.get_model('cms', 'MenuPublication')
    for doc in Document.objects.using(alias).filter(key__in=('menu:main', 'menu:footer')):
        fields = []
        items = without_story(doc.menu_items)
        if items != doc.menu_items:
            doc.menu_items = items
            fields.append('menu_items')
            if doc.draft_version:
                # An editor left open must reload instead of saving the old menu back.
                if doc.published_version == doc.draft_version:
                    doc.published_version += 1
                doc.draft_version += 1
                fields += ['draft_version', 'published_version']
        current = Publication.objects.using(alias).filter(pk=doc.menu_publication_id).first()
        # Publications are immutable: the clean menu is a new one.
        if current and without_story(current.snapshot) != current.snapshot:
            doc.menu_publication_id = Publication.objects.using(alias).create(
                menu=current.menu, snapshot=without_story(current.snapshot), note=NOTE, published_by_repr='Equipo SERTI'
            ).pk
            fields.append('menu_publication')
        if fields:
            doc.save(using=alias, update_fields=fields)


class Migration(migrations.Migration):
    dependencies = [('cms', '0028_alter_homesection_cta_piece')]
    operations = [migrations.RunPython(retire, migrations.RunPython.noop)]
