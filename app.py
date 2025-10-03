from flask import Flask, render_template, request, flash  # type: ignore
import csv
from bs4 import BeautifulSoup as bs
import json
import pandas as pd
import requests

app = Flask(__name__)
app.secret_key = "your_secret_key"  # Required for flash messages

@app.route("/", methods=["POST", "GET"])
def home():
    if request.method == "POST":
        names = []
        flipPrices = []
        data_list = []
        url = "https://flipkart.com/search?q="
        q = request.form["nm"]
        q = q.replace(" ", "+")

        try:
            # Send request to Flipkart
            resp = requests.get(url + q)
            if resp.status_code != 200:
                flash("Failed to fetch data from Flipkart. Please try again later.", "error")
                return render_template("index.html")

            # Parse response
            parsed_html = bs(resp.content, "html.parser")
            product_elements = parsed_html.select("._1fQZEK, ._2kHMtA")  # Flipkart product containers

            # Process Flipkart products
            for product in product_elements:
                try:
                    title = product.select_one("._4rR01T, .s1Q9rs").get_text(strip=True)  # Product title
                    price = product.select_one("._30jeq3").get_text(strip=True).replace("₹", "").replace(",", "")  # Product price
                    url_suffix = product.select_one("a")["href"]  # Product URL
                    product_url = f"https://www.flipkart.com{url_suffix}"

                    # Append product details to list
                    data_list.append({"title": title, "price": price, "url": product_url})
                except Exception as e:
                    print(f"Error parsing Flipkart product: {e}")
                    continue

            if not data_list:
                flash("No products found for the given query on Flipkart.", "info")
                return render_template("index.html")
        except Exception as e:
            print(f"Error fetching Flipkart data: {e}")
            flash("An error occurred while processing Flipkart data. Please try again.", "error")
            return render_template("index.html")

        # Save data to JSON and CSV files
        with open("flipkart.json", "w") as fp:
            json.dump(data_list, fp)

        with open("flipkart.csv", "w") as data_file:
            csv_writer = csv.writer(data_file)
            count = 0
            for data in data_list:
                if count == 0:
                    csv_writer.writerow(data.keys())  # Write headers
                    count += 1
                csv_writer.writerow(data.values())

        # Process product names and prices
        for data in data_list:
            names.append(data["title"])
            flipPrices.append(data["price"])

        # Amazon scraping logic
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/58.0.3029.110 Safari/537.3"
        }
        amazon_list = []
        amazon_name_list = []

        for name in names:
            try:
                def amazon_scrape(product_name):
                    product_name = " ".join(product_name.split(" ")[:2])
                    search_url = f'https://www.amazon.in/s?k={product_name.replace(" ", "+")}'
                    res = requests.get(search_url, headers=headers)
                    soup = bs(res.text, "html.parser")
                    product_element = soup.select_one(".a-text-normal")  # Amazon product title
                    price_element = soup.select_one(".a-price-whole")   # Amazon product price
                    if product_element and price_element:
                        return (product_element.get_text(strip=True), price_element.get_text(strip=True))
                    return ("No similar product", "0")

                amazon_name, amazon_price = amazon_scrape(name)
                amazon_name_list.append(amazon_name)
                amazon_list.append(amazon_price)
            except Exception as e:
                print(f"Error fetching Amazon data: {e}")
                amazon_name_list.append("No similar product")
                amazon_list.append("0")

        # Combine Flipkart and Amazon data
        df = pd.DataFrame(
            list(zip(names, flipPrices, amazon_name_list, amazon_list)),
            columns=["Flipkart_Product_Name", "Flipkart_Price", "Amazon_Product_Name", "Amazon_Price"]
        )

        df.to_csv("flipkartandamazon.csv", index=False)
        stocklist = list(df.values)
        return render_template("index.html", stocklist=stocklist)

    else:
        return render_template("index.html")


@app.route('/stocks')
def Stocks():
    filename = 'flipkartandamazon.csv'
    try:
        data = pd.read_csv(filename, header=0)
        stocklist = list(data.values)
    except FileNotFoundError:
        stocklist = []
        flash("No stock data available. Perform a search first.", "info")
    return render_template('stocks.html', stocklist=stocklist)


@app.route("/<usr>")
def user(usr):
    return f"<h1>{usr}</h1>"


@app.route('/favicon.ico')
def favicon():
    return "", 204  # Suppress favicon request


if __name__ == "__main__":
    app.run(debug=True)
