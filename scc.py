"""Частина 3. DFS-обхід графа, алгоритми Косараджу та Тар'ян"""

from graph import transpose  #отримано з частини 2, ця функція потрібна, щоб розвернути напрямок стрілок графа(для другого обходу графа у Косараджу)


def dfs_order(graph: list[list[int]], start: int, visited: set[int]) -> list[int]:
    """ Ітеративний dfs (дописує вершини в момент виходу)
    >>> g = [[1], [2], []]
    >>> visited = set()
    >>> dfs_order(g, 0, visited)
    [2, 1, 0]
    """
    #у stack будуть записуватися списки [вершина, індекс наступного сусіда для перевірки]
    #у visited будуть вершини, які ми відвідували
    stack = []
    answer = []
    #додаємо початкову вершину:
    stack.append([start, 0])
    visited.add(start)

    while stack != []: #якщо стек стане порожнім це значить, що у нас не залишилося більше невідвіданих вершин досяжних із поточної стартової вершини start
        curr = stack[-1][0] #елемент в якому ми зараз
        next_v = stack[-1][1] #номер елемента, у який зайдемо далі
        if next_v == len(graph[curr]): #означатиме, що це вже останній сусід цієї вершини
            answer.append(curr)
            stack.pop()

        else:
            stack[-1][1] += 1 #ми вже перевірили попереднього сусіда, отже наступним буде з номером на 1 більшим
            curr = graph[curr][next_v] #переходимо в сусідів наступної вершини
            if curr not in visited:
                visited.add(curr)
                stack.append([curr, 0])

    return answer #повертає список із вершин від тої, яка має найменший час виходу, до тих, які мають найбільший


def kosaraju(graph: list[list[int]]) -> list[int]:
    """Алгоритм Косараджу.

    Основна ідея: 2 проходи по графу:
    1: Використовуючи функцію dfs_order пройдемо по графу, зібравши порядок виходу з кожної вершини.
    2: Тією самою функцією dfs_order пройдемо по оберненому графу,
    для кожної вершини записуватимемо номер компоненти, до якої вона входить.

    >>> kosaraju([[1], [2], [0]])
    [0, 0, 0]
    >>> kosaraju([[1], [2], []])
    [0, 1, 2]
    >>> kosaraju([[], [0], [0], [4], [3]])
    [3, 2, 1, 0, 0]
    >>> kosaraju([])
    []
    >>> kosaraju([[0]])
    [0]
    """
    reversed_graph = transpose(graph)  #для другого обходу потрібен розвернутий граф

    visited_1 = set()

    order_1 = []
    #перший обхід по графу:
    for start in range(len(graph)):
        if start not in visited_1:
            order_1_1 = dfs_order(graph, start, visited_1) #(перебираємо всі вершини, бо граф орієнтований і може мати кілька компонент, тож з однієї стартової вершини ми можемо не дійти до всіх інших)
            order_1.extend(order_1_1)

    order_2 = order_1[::-1] #розвертаємо список вершин для обходу
    components = [-1 for el in range(len(graph))]  #спочатку кожен елемент тут це -1, а далі для кожної вершини допишемо номер компоненти, до якої вона входить

    comp = 0 #це номер компоненти, будемо змінювати, потрапляючи в наступну компоненту
    visited_2 = set()
    for el in order_2:
        if components[el] == -1:
            curr_comp = dfs_order(reversed_graph, el, visited_2)
            for v in curr_comp:
                components[v] = comp  #у список components записуємо номер компоненти, до якої увійшла вершина
            comp += 1
    return components #функція поверне список з номерів компонент у відповідності до порядку вершин графа


def tarjan(graph: list[list[int]]) -> list:
    """Алгоритм Тар'ян. Проходить 1 раз по графу, відстежуючи компоненти сильної зв'язності
    >>> tarjan([[1], [2], [0]])
    [0, 0, 0]
    >>> tarjan([[1], [2], [1], [2]])
    [1, 2, 2, 0]
    >>> tarjan([[], [0], [1]])
    [2, 1, 0]
    >>> tarjan([[1], [0], [3], [2]])
    [1, 1, 0, 0]
    >>> tarjan([])
    []
    """
    #у stack будуть записуватися списки [вершина, індекс наступного сусіда для перевірки]
    #у visited будуть вершини, які ми відвідували
    stack = []
    visited = set()
    on_stack = set()
    all_index = {}
    all_components = {}
    vershyna_num = 0

    curr_component = [] #тимчасовий список вершин, які утворять 1 компоненту

    for start in range(len(graph)):
        if start not in visited:
            curr_component.append(start)
            on_stack.add(start)
            stack.append([start, 0, vershyna_num, vershyna_num]) #[вершина, індекс наступного сусіда, номер по порядку, lowlink(найменший порядковий номер, до вершини з яким можна дотягнутися з поточної вершини)]
            visited.add(start)
            all_index[start] = vershyna_num
            while stack != []: #якщо стек стане порожнім це значить, що у нас не залишилося більше невідвіданих вершин досяжних із поточної стартової вершини start
                curr = stack[-1][0] #елемент в якому ми зараз
                next_v = stack[-1][1] #номер елемента, у який зайдемо далі
                if next_v == len(graph[curr]): #сусіди закінчилися?
                    if stack[-1][3] == stack[-1][2]: #перевіримо чи вершина є коренем дерева-компоненти
                        group = []
                        while True: #цикл для того, щоб не взяти зайвих вершин із curr_component у нашу компоненту
                            last = curr_component.pop()
                            on_stack.remove(last)
                            group.append(last)
                            if last == curr:
                                break
                        all_components[len(all_components) + 1] = group #додаємо утворену компоненту в наш словник компонент
                    popped = stack.pop()
                    if stack != [] and popped[3] < stack[-1][3]:
                        stack[-1][3] = popped[3] #оновлюємо lowlink батька, якщо через дитину можна дістатися до ранішої вершини

                else: #у вершини ще є неперевірені сусіди
                    stack[-1][1] += 1 #ми вже перевірили попереднього сусіда, отже наступним буде з номером на 1 більшим
                    neighbor = graph[curr][next_v] #переходимо в сусідів наступної вершини
                    if neighbor not in visited: #повністю нова вершина
                        vershyna_num += 1
                        all_index[neighbor] = vershyna_num
                        visited.add(neighbor)
                        curr_component.append(neighbor)
                        on_stack.add(neighbor)
                        stack.append([neighbor, 0, vershyna_num, vershyna_num])
                    elif neighbor in on_stack: #це не повністю нова вершина
                        if all_index[neighbor] < stack[-1][3]:
                            stack[-1][3] = all_index[neighbor]
        vershyna_num += 1

    answer = [-1] * len(graph)
    for num, group in all_components.items():
        for vershyna in group:
            answer[vershyna] = len(all_components) - num
    return answer


if __name__ == "__main__":
    import doctest
    doctest.testmod()
