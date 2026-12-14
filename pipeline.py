from kfp import dsl, compiler
from kfp.dsl import Dataset, Model, Input, Output


PACKAGES = [
    "numpy==1.26.4",
    "pandas==2.2.3",
    "scikit-learn==1.5.2",
    "joblib==1.4.2"
]


@dsl.component(
    base_image="python:3.10-slim",
    packages_to_install=PACKAGES
)
def load_data(dataset: Output[Dataset]):
    import pandas as pd

    url = (
        "https://raw.githubusercontent.com/"
        "alexeygrigorev/datasets/master/laptops.csv"
    )

    df = pd.read_csv(url)

    df = df[["CPU", "RAM", "Storage", "GPU", "Final Price"]]

    df["GPU"] = df["GPU"].fillna("Not specified")
    df = df.dropna()

    df.to_csv(dataset.path, index=False)

    print(f"Loaded laptops: {len(df)}")
    print(df.head())


@dsl.component(
    base_image="python:3.10-slim",
    packages_to_install=PACKAGES
)
def train_model(
    dataset: Input[Dataset],
    model: Output[Model]
):
    import pandas as pd
    import joblib

    from sklearn.feature_extraction import DictVectorizer
    from sklearn.tree import DecisionTreeRegressor
    from sklearn.pipeline import make_pipeline
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import mean_absolute_error

    df = pd.read_csv(dataset.path)

    X = df.drop(columns=["Final Price"]).to_dict("records")
    y = df["Final Price"]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y,
        test_size=0.2,
        random_state=42
    )

    regressor = make_pipeline(
        DictVectorizer(),
        DecisionTreeRegressor(
            max_depth=8,
            random_state=42
        )
    )

    regressor.fit(X_train, y_train)

    predictions = regressor.predict(X_test)
    mae = mean_absolute_error(y_test, predictions)

    joblib.dump(regressor, model.path)

    print(f"Training samples: {len(X_train)}")
    print(f"Testing samples: {len(X_test)}")
    print(f"Mean absolute error: {mae:.2f} EUR")
    print("Model saved successfully")


@dsl.component(
    base_image="python:3.10-slim",
    packages_to_install=PACKAGES
)
def predict_price(
    model: Input[Model],
    cpu: str,
    ram: int,
    storage: int,
    gpu: str
) -> float:
    import joblib

    regressor = joblib.load(model.path)

    laptop = {
        "CPU": cpu,
        "RAM": ram,
        "Storage": storage,
        "GPU": gpu
    }

    price = float(regressor.predict([laptop])[0])

    print(f"Laptop configuration: {laptop}")
    print(f"Predicted price: {price:.2f} EUR")

    return round(price, 2)


@dsl.pipeline(
    name="laptop-price-prediction",
    description="Laptop price prediction using Decision Tree"
)
def laptop_pipeline(
    cpu: str = "Intel Core i7",
    ram: int = 16,
    storage: int = 512,
    gpu: str = "RTX 3050"
):
    data_task = load_data().set_caching_options(False)

    train_task = train_model(
        dataset=data_task.outputs["dataset"]
    ).set_caching_options(False)

    predict_price(
        model=train_task.outputs["model"],
        cpu=cpu,
        ram=ram,
        storage=storage,
        gpu=gpu
    ).set_caching_options(False)


if __name__ == "__main__":
    compiler.Compiler().compile(
        pipeline_func=laptop_pipeline,
        package_path="pipeline.yaml"
    )