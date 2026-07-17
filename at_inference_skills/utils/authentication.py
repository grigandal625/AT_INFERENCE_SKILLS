from asgiref.sync import async_to_sync
from at_queue.core.at_component import ATComponent
from at_queue.core.exceptions import ExternalMethodException
from django.contrib.auth import get_user_model
from django.utils.translation import gettext_lazy as _
from rest_framework import exceptions
from rest_framework.authentication import TokenAuthentication
from rest_framework.request import Request

User = get_user_model()


class ATAuthentication(TokenAuthentication):
    component_name: str | None = None
    request: Request = None

    @property
    def component(self) -> ATComponent:
        if not self.request:
            raise RuntimeError("Request is not set")
        if self.component_name:
            component: ATComponent = self.request.scope.get(
                "components", {}).get(self.component_name)
            if not component:
                for cmp in self.request.scope.get("components", {}).values():
                    if cmp.__class__.__name__ == self.component_name or cmp.name == self.component_name:
                        component = cmp
                        break

            if not component:
                raise exceptions.APIException(
                    f"Component {self.component_name} not found")
        else:
            component = next(iter(self.request.scope.get(
                "components", {}).values()), None)
            if not component:
                raise exceptions.APIException("Component not found")
        return component

    def authenticate(self, request):
        self.request = request
        return super().authenticate(request)

    def authenticate_credentials(self, key):
        return async_to_sync(self.aauthenticate_credentials)(key)

    async def aauthenticate_credentials(self, key):
        component = self.component

        try:
            user_id_or_token = await component.get_user_id_or_token(key, raize_on_failed=True)
        except ExternalMethodException as e:
            if "Invalid token" in str(e):
                raise exceptions.AuthenticationFailed(_('Invalid token.'))

        self.request.user_id = str(user_id_or_token)
        try:
            data = await component.exec_external_method(
                reciever="AuthWorker",
                methode_name="me",
                method_args={},
                auth_token=key
            )
        except ExternalMethodException:
            return User(id=self.request.user_id, username=None), None

        init_data = {
            key: value for key, value in data.items()
            if key in [
                f.name for f in User._meta.get_fields()
                if not f.is_relation
            ]
        }

        return User(**init_data), None
