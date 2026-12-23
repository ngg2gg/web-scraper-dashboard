import { expect, it } from "vitest";
import { group, compare, own, type Listing } from "./data";
const offers = [
  { sku: "a1", title: "Headphones", store: own, price: 500 },
  { sku: "a1", title: "Headphones", store: "Shop", price: 400 },
  { sku: "b1", title: "Camera", store: "Shop", available: false, price: 800 },
] as Listing[];
const products = group(offers);
it("compares equivalent SKUs only", () => {
  expect(products[0].gap).toBe(25);
  expect(products[1].gap).toBeNull();
});
it("combines search, stock and sorting", () => {
  expect(compare(products, "SHOP", "Out of stock", "title", true)).toEqual([
    products[1],
  ]);
  expect(compare(products, "a1", "Above market", "gap", true)).toEqual([
    products[0],
  ]);
  expect(compare(products, "", "All products", "Shop", false)[0].sku).toBe(
    "b1",
  );
});
