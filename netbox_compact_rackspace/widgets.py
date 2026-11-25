# netbox_compact_rackspace/widgets.py
from extras.dashboard.widgets import DashboardWidget, register_widget
from .views import CompactRackSpaceView # Импортируем ваше представление

@register_widget
class CompactRackSpaceWidget(DashboardWidget):
    # Эти атрибуты определяют, как виджет будет выглядеть по умолчанию
    default_title = 'Компактный RackSpace'
    description = 'Отображение всех стоек в виде компактной матрицы утилизации'
    width = 12  # Занимает всю ширину (от 1 до 12)
    height = 6  # Высота в строках

    def render(self, request):
        # Этот метод вызывается для отрисовки содержимого виджета.
        # Мы просто создаем экземпляр вашего View и вызываем его get-метод.
        view = CompactRackSpaceView()
        view.request = request
        view.args = ()
        view.kwargs = {}
        return view.get(request).content