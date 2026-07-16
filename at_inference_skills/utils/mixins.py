from adrf import viewsets
from at_queue.core.at_component import ATComponent
from at_queue.core.at_component import Union
from pydantic import BaseModel
from rest_framework import exceptions

from at_inference_skills.utils.serializers import AuthTokenParamSerializer


class UserData(BaseModel):
    id: int
    last_login: str
    is_superuser: bool
    username: str
    first_name: str
    last_name: str
    email: str
    is_staff: bool
    is_active: bool
    date_joined: str
    groups: list
    user_permissions: list


class ComponentMixin:
    component_name: str | None = None
    user_id: str = None
    user_data: UserData = None
    user_id_field: str = "user_id"

    @property
    def component(self: Union[viewsets.GenericViewSet, "ComponentMixin"]) -> ATComponent:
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

    async def get_user_id_or_auth_token(self: Union[viewsets.GenericViewSet, "ComponentMixin"]) -> str:

        serializer = AuthTokenParamSerializer(data=self.request.query_params)
        await serializer.ais_valid(raise_exception=True)
        auth_token = serializer.data.get("auth_token")

        component = self.component

        user_id_or_token = await component.get_user_id_or_token(auth_token, raize_on_failed=False)
        self.user_id = str(user_id_or_token)
        return str(user_id_or_token)

    async def get_user_data(self: Union[viewsets.GenericViewSet, "ComponentMixin"]) -> UserData:
        serializer = AuthTokenParamSerializer(data=self.request.query_params)
        await serializer.ais_valid(raise_exception=True)
        auth_token = serializer.data.get("auth_token")

        component = self.component

        try:
            data = await component.exec_external_method(
                reciever="ATUser",
                method="me",
                method_args={},
                auth_token=auth_token
            )
        except Exception as e:
            raise exceptions.APIException(str(e))

        self.user_data = UserData(**data)
        return self.user_data
