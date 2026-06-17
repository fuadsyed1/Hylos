from rules.rule_service import (
    seed_rules,
    get_all_rules,
    get_rule_by_key
)

print(seed_rules())

rules = get_all_rules()

print("\nTOTAL RULES:")
print(len(rules))

print("\nALL RULES:")
for rule in rules:
    print(rule["rule_key"])

print("\nTARGET PROPERTY RULE:")
print(get_rule_by_key("target_property"))