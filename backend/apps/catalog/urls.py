from rest_framework.routers import SimpleRouter

from .views import PrincipalViewSet

router = SimpleRouter()
router.register("principals", PrincipalViewSet, basename="principal")

urlpatterns = router.urls
