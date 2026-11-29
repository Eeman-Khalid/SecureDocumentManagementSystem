from .models import DocumentShare


def get_document_permission(user, document):

    if not user.is_authenticated:
        return None

    if document.owner_id == user.id:
        return "owner"

    share = DocumentShare.objects.filter(
        document=document,
        shared_with=user,
        is_active=True
    ).values_list("permission", flat=True).first()

    return share


def can_view_document(user, document):

    permission = get_document_permission(user, document)

    return permission in ["owner", "viewer", "editor"]


def can_edit_document(user, document):

    permission = get_document_permission(user, document)

    return permission in ["owner", "editor"]


def can_manage_sharing(user, document):

    return (
        user.is_authenticated
        and document.owner_id == user.id
    )