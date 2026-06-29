import json

with open('test_cases_list.json', 'r') as f:
    data = json.load(f)

total = len(data['test_cases'])
with_components = [tc for tc in data['test_cases'] if tc['components'] and tc['components'] != ['']]

print(f'Total test cases: {total}')
print(f'Test cases with components: {len(with_components)}')

if with_components:
    print('\nSample components:')
    for tc in with_components[:5]:
        print(f"  {tc['key']}: {tc['components']}")
else:
    print('\nNo test cases have component data in the first 5000 fetched.')
    print('Components are likely not assigned in Jira or not populated in Zephyr API.')
