from datetime import date


async def create_account(client):
    response = await client.post(
        "/accounts",
        json={
            "sf_account_id": "001DEMO000000001",
            "name": "Acme Cloud Labs",
            "industry": "Technology",
            "annual_revenue": "1250000.00",
            "employee_count": 42,
            "billing_country": "US",
            "lifecycle_stage": "customer",
            "is_active": True,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


async def create_product(client):
    response = await client.post(
        "/products",
        json={
            "sf_product_id": "01tDEMO000000001",
            "sku": "CRM-SYNC-PRO",
            "name": "CRM Sync Pro",
            "family": "Integration",
            "description": "Salesforce data synchronization package.",
            "unit_price": "99.00",
            "currency": "USD",
            "inventory_count": 500,
            "is_active": True,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


async def create_opportunity(client, account_id):
    response = await client.post(
        "/opportunities",
        json={
            "account_id": account_id,
            "sf_opportunity_id": "006DEMO000000001",
            "name": "Acme Renewal",
            "stage": "Proposal",
            "amount": "24000.00",
            "currency": "USD",
            "probability": 60,
            "close_date": str(date(2026, 12, 31)),
            "forecast_category": "Best Case",
            "is_won": False,
        },
    )
    assert response.status_code == 201, response.text
    return response.json()


async def assert_crud_cycle(client, path, create_payload, update_payload, expected_update):
    created = await client.post(path, json=create_payload)
    assert created.status_code == 201, created.text
    body = created.json()
    entity_id = body["id"]

    listed = await client.get(path)
    assert listed.status_code == 200
    assert any(str(item["id"]) == str(entity_id) for item in listed.json())

    fetched = await client.get(f"{path}/{entity_id}")
    assert fetched.status_code == 200
    assert str(fetched.json()["id"]) == str(entity_id)

    updated = await client.patch(f"{path}/{entity_id}", json=update_payload)
    assert updated.status_code == 200, updated.text
    assert updated.json()[expected_update[0]] == expected_update[1]

    deleted = await client.delete(f"{path}/{entity_id}")
    assert deleted.status_code == 204

    missing = await client.get(f"{path}/{entity_id}")
    assert missing.status_code == 404


async def test_system_and_documentation_routes(client):
    health = await client.get("/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok"}

    relationships = await client.get("/schema/relationships")
    assert relationships.status_code == 200
    assert relationships.json()["many_to_many"]["tables"] == [
        "opportunities",
        "products",
        "opportunity_products",
    ]

    openapi = await client.get("/openapi.json")
    assert openapi.status_code == 200
    assert "/accounts" in openapi.json()["paths"]
    assert "BearerAuth" in openapi.json()["components"]["securitySchemes"]


async def test_authentication_is_required_for_crud(public_client):
    response = await public_client.get("/accounts")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


async def test_readonly_role_cannot_write(client):
    response = await client.post(
        "/accounts",
        headers={"Authorization": "Bearer demo-read-token"},
        json={
            "sf_account_id": "001DEMO000000009",
            "name": "Read Only Blocked",
            "industry": "Technology",
            "annual_revenue": "100.00",
            "employee_count": 1,
            "billing_country": "US",
            "lifecycle_stage": "prospect",
            "is_active": True,
        },
    )
    assert response.status_code == 403


async def test_sales_role_can_read_but_cannot_delete(client):
    account = await create_account(client)
    read_response = await client.get(
        f"/accounts/{account['id']}", headers={"Authorization": "Bearer demo-sales-token"}
    )
    assert read_response.status_code == 200
    assert read_response.headers["x-authenticated-role"] == "sales"

    delete_response = await client.delete(
        f"/accounts/{account['id']}", headers={"Authorization": "Bearer demo-sales-token"}
    )
    assert delete_response.status_code == 403


async def test_attack_probe_is_blocked(public_client):
    response = await public_client.get(
        "/accounts?search=' OR 1=1 --",
        headers={
            "Authorization": "Bearer demo-admin-token",
            "X-Forwarded-For": "198.51.100.20",
        },
    )
    assert response.status_code == 400
    assert response.headers["x-security-action"] == "blocked"
    assert response.json()["reason"] == "sql_injection_probe"


async def test_rate_limit_blocks_excessive_requests(public_client):
    headers = {
        "Authorization": "Bearer demo-admin-token",
        "X-Forwarded-For": "198.51.100.21",
    }
    last_response = None
    for _ in range(121):
        last_response = await public_client.get("/health", headers=headers)

    assert last_response is not None
    assert last_response.status_code == 429
    assert last_response.headers["x-ratelimit-remaining"] == "0"


async def test_repeated_auth_failures_are_temporarily_blocked(public_client):
    headers = {"X-Forwarded-For": "198.51.100.22"}
    for _ in range(5):
        response = await public_client.get("/accounts", headers=headers)
        assert response.status_code == 401

    blocked = await public_client.get("/accounts", headers=headers)
    assert blocked.status_code == 429
    assert blocked.json()["detail"] == "Too many failed authentication attempts."


async def test_accounts_crud(client):
    await assert_crud_cycle(
        client,
        "/accounts",
        {
            "sf_account_id": "001DEMO000000002",
            "name": "Northwind Revenue Ops",
            "industry": "Consulting",
            "annual_revenue": "950000.00",
            "employee_count": 25,
            "billing_country": "CA",
            "lifecycle_stage": "prospect",
            "is_active": True,
        },
        {"lifecycle_stage": "customer"},
        ("lifecycle_stage", "customer"),
    )


async def test_account_profiles_crud(client):
    account = await create_account(client)
    await assert_crud_cycle(
        client,
        "/account-profiles",
        {
            "account_id": account["id"],
            "legal_name": "Acme Cloud Labs LLC",
            "tax_id": "TAX-ACME-001",
            "website": "https://acme.example",
            "phone": "+1-555-0100",
            "timezone": "America/New_York",
            "preferred_currency": "USD",
            "data_residency_region": "US",
            "sync_status": "pending",
        },
        {"sync_status": "synced"},
        ("sync_status", "synced"),
    )


async def test_account_profile_requires_existing_account(client):
    response = await client.post(
        "/account-profiles",
        json={
            "account_id": 9999,
            "legal_name": "Missing Parent LLC",
            "tax_id": "TAX-MISSING-001",
            "website": "https://missing.example",
            "phone": "+1-555-0198",
            "timezone": "UTC",
            "preferred_currency": "USD",
            "data_residency_region": "US",
            "sync_status": "pending",
        },
    )
    assert response.status_code == 422
    assert "existing account_id" in response.json()["detail"]


async def test_contacts_crud(client):
    account = await create_account(client)
    await assert_crud_cycle(
        client,
        "/contacts",
        {
            "account_id": account["id"],
            "sf_contact_id": "003DEMO000000001",
            "first_name": "Maya",
            "last_name": "Chen",
            "email": "maya.chen@example.com",
            "title": "VP Sales",
            "phone": "+1-555-0101",
            "lead_source": "Partner",
            "is_primary": True,
            "is_active": True,
        },
        {"title": "Chief Revenue Officer"},
        ("title", "Chief Revenue Officer"),
    )


async def test_products_crud(client):
    await assert_crud_cycle(
        client,
        "/products",
        {
            "sf_product_id": "01tDEMO000000002",
            "sku": "DATA-QUALITY-ADDON",
            "name": "Data Quality Add-on",
            "family": "Data",
            "description": "Validation and dedupe tools.",
            "unit_price": "49.00",
            "currency": "USD",
            "inventory_count": 1000,
            "is_active": True,
        },
        {"inventory_count": 990},
        ("inventory_count", 990),
    )


async def test_opportunities_crud(client):
    account = await create_account(client)
    await assert_crud_cycle(
        client,
        "/opportunities",
        {
            "account_id": account["id"],
            "sf_opportunity_id": "006DEMO000000002",
            "name": "Implementation Project",
            "stage": "Discovery",
            "amount": "12000.00",
            "currency": "USD",
            "probability": 30,
            "close_date": "2026-10-15",
            "forecast_category": "Pipeline",
            "is_won": False,
        },
        {"stage": "Negotiation"},
        ("stage", "Negotiation"),
    )


async def test_opportunity_products_crud(client):
    account = await create_account(client)
    product = await create_product(client)
    opportunity = await create_opportunity(client, account["id"])

    await assert_crud_cycle(
        client,
        "/opportunity-products",
        {
            "opportunity_id": opportunity["id"],
            "product_id": product["id"],
            "sf_line_item_id": "00kDEMO000000001",
            "quantity": 3,
            "unit_price": "99.00",
            "discount_percent": "10.00",
            "service_start": "2026-07-01",
            "service_end": "2027-06-30",
            "line_status": "draft",
        },
        {"line_status": "approved"},
        ("line_status", "approved"),
    )


async def test_constraint_errors_are_clear(client):
    account = await create_account(client)
    payload = {
        "account_id": account["id"],
        "legal_name": "Duplicate Profile Co",
        "tax_id": "TAX-DUP-001",
        "website": "https://duplicate.example",
        "phone": "+1-555-0199",
        "timezone": "UTC",
        "preferred_currency": "USD",
        "data_residency_region": "US",
        "sync_status": "pending",
    }
    first = await client.post("/account-profiles", json=payload)
    assert first.status_code == 201
    second = await client.post("/account-profiles", json={**payload, "tax_id": "TAX-DUP-002"})
    assert second.status_code == 409
    assert "constraint" in second.json()["detail"].lower()
